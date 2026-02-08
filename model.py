"""
Quantum CNN Model for Flood Detection
======================================

A hybrid quantum-classical neural network using Qiskit for quantum circuit simulation
and PyTorch for classical layers. Designed for binary flood detection from satellite imagery.

Architecture:
- 3 Classical Convolutional Layers (feature extraction)
- 4-Qubit Quantum Circuit (quantum feature processing)
- 1 Dense Layer (classification)

Usage:
    from model import load_model, predict_image
    
    # Load trained model
    model = load_model('model-bell-2.pt')
    
    # Make prediction
    prediction, confidence = predict_image(model, 'path/to/image.jpg')
    print(f"Prediction: {prediction}, Confidence: {confidence:.2f}%")
"""

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.autograd import Function
import qiskit
from qiskit.circuit import Parameter
from qiskit_aer import Aer
from PIL import Image
import matplotlib.pyplot as plt
from typing import Tuple, Optional
import warnings

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')


# ============================================================================
# CONFIGURATION
# ============================================================================

NUM_QUBITS = 4
NUM_SHOTS = 800
SHIFT = np.pi / 4
SIMULATOR = Aer.get_backend('qasm_simulator')

# Generate all possible quantum circuit outputs
def create_QC_OUTPUTS():
    """Generate all possible 4-qubit measurement outcomes (16 bitstrings)"""
    import itertools
    measurements = list(itertools.product([0, 1], repeat=NUM_QUBITS))
    return [''.join([str(bit) for bit in measurement]) for measurement in measurements]

QC_OUTPUTS = create_QC_OUTPUTS()


# ============================================================================
# QUANTUM CIRCUIT
# ============================================================================

class QiskitCircuit:
    """
    4-Qubit Parametric Quantum Circuit for Hybrid Quantum-Classical ML
    
    Circuit Structure:
        1. Entanglement Layer: H(q0), CNOT gates
        2. Parametric Layer: RY rotations with trainable parameters
        3. Mixing Layer: Additional CNOT gates
        4. Measurement: All qubits measured
    
    Args:
        n_qubits (int): Number of qubits (fixed at 4)
        backend: Qiskit backend for simulation
        shots (int): Number of measurement shots per execution
    """
    
    def __init__(self, n_qubits: int, backend, shots: int):
        n_qubits = 4  # Fixed architecture
        self.circuit = qiskit.QuantumCircuit(n_qubits)
        self.n_qubits = n_qubits
        self.thetas = [Parameter(f"theta_{i}") for i in range(4)]
        
        # Entanglement layer
        self.circuit.h(0)
        self.circuit.cx(0, 1)
        self.circuit.cx(1, 2)
        self.circuit.cx(3, 2)
        
        self.circuit.barrier()
        
        # Parametric rotation layer
        for k in range(4):
            self.circuit.ry(self.thetas[k], k)
        
        self.circuit.barrier()
        
        # Mixing layer
        self.circuit.cx(1, 0)
        self.circuit.cx(2, 1)
        self.circuit.cx(1, 0)
        
        self.circuit.measure_all()
        
        self.backend = backend
        self.shots = shots
    
    def N_qubit_expectation_Z(self, counts: dict, shots: int, nr_qubits: int) -> np.ndarray:
        """Convert measurement counts to probability distribution"""
        expects = np.zeros(len(QC_OUTPUTS))
        for k in range(len(QC_OUTPUTS)):
            key = QC_OUTPUTS[k]
            perc = counts.get(key, 0) / shots
            expects[k] = perc
        return expects
    
    def run(self, params_tensor: torch.Tensor) -> np.ndarray:
        """
        Execute quantum circuit with given parameters
        
        Args:
            params_tensor: Tensor of shape (NUM_QUBITS,) with rotation angles
            
        Returns:
            Array of 16 probabilities (one per bitstring)
        """
        # Convert to Python floats
        param_values = params_tensor.detach().cpu().numpy().tolist()
        
        # Build parameter binding dictionary
        param_bind = {
            param: val
            for param, val in zip(self.circuit.parameters, param_values)
        }
        
        # Bind parameters and execute
        bound_circuit = self.circuit.assign_parameters(param_bind)
        job_sim = SIMULATOR.run(bound_circuit, shots=self.shots)
        result_sim = job_sim.result()
        counts = result_sim.get_counts(bound_circuit)
        
        return self.N_qubit_expectation_Z(counts, self.shots, self.n_qubits)


# ============================================================================
# PYTORCH AUTOGRAD INTEGRATION
# ============================================================================

class TorchCircuit(Function):
    """
    PyTorch Autograd Function for Quantum Circuit
    
    Implements parameter-shift rule for computing gradients:
        ∂f/∂θᵢ ≈ [f(θᵢ + π/4) - f(θᵢ - π/4)] / 2
    """
    
    @staticmethod
    def forward(ctx, i: torch.Tensor) -> torch.Tensor:
        """Forward pass through quantum circuit"""
        if not hasattr(ctx, 'QiskitCirc'):
            ctx.QiskitCirc = QiskitCircuit(NUM_QUBITS, SIMULATOR, shots=NUM_SHOTS)
        
        exp_value = ctx.QiskitCirc.run(i)
        result = torch.tensor(exp_value, dtype=torch.float32).unsqueeze(0)
        ctx.save_for_backward(result, i)
        
        return result
    
    @staticmethod
    def backward(ctx, grad_output: torch.Tensor) -> torch.Tensor:
        """Backward pass using parameter-shift rule"""
        forward_tensor, i = ctx.saved_tensors
        input_numbers = i
        gradients = []
        
        for k in range(NUM_QUBITS):
            # Shift parameter right
            shift_right = input_numbers.detach().clone()
            shift_right[k] = shift_right[k] + SHIFT
            
            # Shift parameter left
            shift_left = input_numbers.detach().clone()
            shift_left[k] = shift_left[k] - SHIFT
            
            # Compute gradient via parameter-shift rule
            expectation_right = ctx.QiskitCirc.run(shift_right)
            expectation_left = ctx.QiskitCirc.run(shift_left)
            
            gradient = torch.tensor(expectation_right, dtype=torch.float32) - \
                      torch.tensor(expectation_left, dtype=torch.float32)
            gradients.append(gradient)
        
        result = torch.stack(gradients)
        return (result * grad_output).T


# ============================================================================
# QUANTUM CNN MODEL
# ============================================================================

class Net(nn.Module):
    """
    Hybrid Quantum-Classical CNN for Flood Detection
    
    Architecture:
        - Conv2D(3→16, 3x3) + MaxPool + ReLU
        - Conv2D(16→32, 3x3) + MaxPool + ReLU  
        - Conv2D(32→64, 3x3) + MaxPool + ReLU
        - FC(2304→4) → Quantum Circuit (4 qubits)
        - Quantum Circuit → 16 probabilities
        - FC(16→2) → Classification (flood vs no-flood)
    
    Input: (batch, 3, 64, 64) RGB images
    Output: (batch, 2) logits for binary classification
    """
    
    def __init__(self):
        super(Net, self).__init__()
        self.conv1 = nn.Conv2d(3, 16, kernel_size=3)
        self.conv2 = nn.Conv2d(16, 32, kernel_size=3)
        self.conv3 = nn.Conv2d(32, 64, kernel_size=3)
        
        self.fc4 = nn.Linear(2304, NUM_QUBITS)
        self.qc = QiskitCircuit(NUM_QUBITS, SIMULATOR, shots=NUM_SHOTS)
        self.fc5 = nn.Linear(16, 2)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass through hybrid network
        
        Args:
            x: Input tensor of shape (batch, 3, 64, 64)
            
        Returns:
            Logits of shape (batch, 2)
        """
        # Classical CNN feature extraction
        x = F.relu(F.max_pool2d(self.conv1(x), 2))
        x = F.relu(F.max_pool2d(self.conv2(x), 2))
        x = F.relu(F.max_pool2d(self.conv3(x), 2))
        
        x = x.view(-1, 2304)
        
        # Reduce to quantum circuit parameters
        x = self.fc4(x)
        x = np.pi * torch.tanh(x)  # Constrain to [-π, π]
        
        # Quantum circuit processing
        x_for_qc = x[0, :len(self.qc.circuit.parameters)]
        x_qc = TorchCircuit.apply(x_for_qc)
        
        # Final classification
        x = self.fc5(x_qc)
        
        return x
    
    def predict(self, x: torch.Tensor) -> torch.Tensor:
        """
        Make prediction on input tensor
        
        Args:
            x: Input tensor of shape (batch, 3, 64, 64)
            
        Returns:
            Predicted class (0=flood, 1=no-flood)
        """
        pred = self.forward(x)
        ans = torch.argmax(pred, dim=1).item()
        return torch.tensor(ans)


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def load_model(checkpoint_path: str, device: str = 'cpu') -> Net:
    """
    Load trained quantum CNN model from checkpoint
    
    Args:
        checkpoint_path: Path to .pt checkpoint file
        device: 'cpu' or 'cuda'
        
    Returns:
        Loaded model in evaluation mode
        
    Example:
        >>> model = load_model('model-bell-2.pt')
        >>> model.eval()
    """
    model = Net()
    
    try:
        checkpoint = torch.load(checkpoint_path, map_location=device)
        
        # Handle both full checkpoint and state_dict only
        if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
            model.load_state_dict(checkpoint['model_state_dict'])
            print(f"✓ Loaded checkpoint from epoch {checkpoint.get('epoch', 'unknown')}")
        else:
            model.load_state_dict(checkpoint)
            print(f"✓ Loaded model state dict")
            
    except Exception as e:
        print(f"✗ Error loading model: {e}")
        raise
    
    model.eval()
    return model


def preprocess_image(image_path: str, target_size: Tuple[int, int] = (64, 64)) -> torch.Tensor:
    """
    Preprocess image for model input
    
    Args:
        image_path: Path to image file
        target_size: Target (height, width) 
        
    Returns:
        Preprocessed tensor of shape (1, 3, 64, 64)
    """
    try:
        # Load image
        img = plt.imread(image_path)
        
        # Handle grayscale
        if img.ndim == 2:
            img = np.stack([img] * 3, axis=-1)
        
        # Handle RGBA
        if img.shape[-1] == 4:
            img = img[:, :, :3]
        
        # Resize
        img = np.array(
            Image.fromarray((img * 255).astype(np.uint8)).resize(target_size)
        ) / 255.0
        
        # Convert to tensor (channel-first)
        x = torch.tensor(np.transpose(img, (2, 0, 1)), dtype=torch.float32).unsqueeze(0)
        
        return x
        
    except Exception as e:
        print(f"✗ Error preprocessing image: {e}")
        raise


def predict_image(model: Net, image_path: str, class_names: list = None) -> Tuple[str, float]:
    """
    Predict flood/no-flood for a single image
    
    Args:
        model: Trained quantum CNN model
        image_path: Path to image file
        class_names: List of class names (default: ['flood', 'no flood'])
        
    Returns:
        Tuple of (predicted_class_name, confidence_percentage)
        
    Example:
        >>> model = load_model('model-bell-2.pt')
        >>> prediction, confidence = predict_image(model, 'test_image.jpg')
        >>> print(f"{prediction}: {confidence:.1f}%")
        flood: 87.3%
    """
    if class_names is None:
        class_names = ['flood', 'no flood']
    
    # Preprocess image
    x = preprocess_image(image_path)
    
    # Make prediction
    with torch.no_grad():
        output = model(x)
        probabilities = torch.softmax(output, dim=1)
        predicted_class = torch.argmax(probabilities, dim=1).item()
        confidence = probabilities[0, predicted_class].item() * 100
    
    return class_names[predicted_class], confidence


def predict_batch(model: Net, image_paths: list, class_names: list = None) -> list:
    """
    Predict flood/no-flood for multiple images
    
    Args:
        model: Trained quantum CNN model
        image_paths: List of image file paths
        class_names: List of class names
        
    Returns:
        List of tuples (image_path, predicted_class, confidence)
    """
    if class_names is None:
        class_names = ['flood', 'no flood']
    
    results = []
    for img_path in image_paths:
        try:
            pred_class, confidence = predict_image(model, img_path, class_names)
            results.append((img_path, pred_class, confidence))
        except Exception as e:
            print(f"✗ Error predicting {img_path}: {e}")
            results.append((img_path, "error", 0.0))
    
    return results


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

if __name__ == "__main__":
    """
    Example usage of the quantum CNN model
    """
    print("=" * 70)
    print(" " * 15 + "QUANTUM CNN FLOOD DETECTION MODEL")
    print("=" * 70)
    
    # Load model
    print("\n1. Loading model...")
    try:
        model = load_model('model-bell-2.pt')
        print(f"   Model loaded successfully!")
    except FileNotFoundError:
        print("   ✗ Model checkpoint not found. Please train the model first.")
        print("   ✗ Expected file: model-bell-2.pt")
        exit(1)
    
    # Model info
    print("\n2. Model Information:")
    total_params = sum(p.numel() for p in model.parameters())
    print(f"   Total Parameters: {total_params:,}")
    print(f"   Quantum Qubits: {NUM_QUBITS}")
    print(f"   Measurement Shots: {NUM_SHOTS}")
    
    # Example prediction
    print("\n3. Example Prediction:")
    print("   To use this model in your code:")
    print("""
    from model import load_model, predict_image
    
    # Load model
    model = load_model('model-bell-2.pt')
    
    # Predict single image
    prediction, confidence = predict_image(model, 'image.jpg')
    print(f"Prediction: {prediction} ({confidence:.1f}% confidence)")
    
    # Or for batch predictions
    from model import predict_batch
    results = predict_batch(model, ['img1.jpg', 'img2.jpg', 'img3.jpg'])
    for path, pred, conf in results:
        print(f"{path}: {pred} ({conf:.1f}%)")
    """)
    
    print("\n" + "=" * 70)
    print("✓ Model ready for integration with FastAPI backend!")
    print("=" * 70)
