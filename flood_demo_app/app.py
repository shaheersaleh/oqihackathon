from fastapi import FastAPI, Request, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import uvicorn
import numpy as np
from typing import List, Optional
from model import FloodShelterQAOA
from pretrained_data import get_region_data

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Initialize model
model = FloodShelterQAOA(grid_size=6, num_shelters=4)

class OptimizationRequest(BaseModel):
    num_shelters: Optional[int] = 4
    region: Optional[str] = None
    population_grid: Optional[List[List[float]]] = None
    risk_grid: Optional[List[List[float]]] = None

@app.get("/")
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/optimize")
async def optimize(request: OptimizationRequest):
    try:
        grid_size = 6
        
        # Use pre-trained regional data if region is provided
        if request.region and request.region != "":
            region_data = get_region_data(request.region)
            population_grid = region_data["population_grid"]
            flood_risk_grid = region_data["risk_grid"]
            print(f"📍 Using pre-trained data for: {region_data['name']}")
        elif request.population_grid:
            population_grid = np.array(request.population_grid)
            grid_size = population_grid.shape[0]
            flood_risk_grid = np.array(request.risk_grid) if request.risk_grid else np.random.uniform(0.1, 0.9, size=(grid_size, grid_size))
        else:
            # Fallback to random data
            population_grid = np.random.uniform(0.5, 12.0, size=(grid_size, grid_size))
            flood_risk_grid = np.random.uniform(0.1, 0.9, size=(grid_size, grid_size))

        # Update model parameters
        model.grid_size = grid_size
        model.num_shelters = request.num_shelters
        model.N = grid_size * grid_size
        
        # Load data
        model.load_real_data(population_grid, flood_risk_grid)
        
        # Run optimization
        results = model.solve(num_trials=50) # Reduced trials for speed in demo
        
        def convert_numpy(obj):
            if isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, dict):
                return {k: convert_numpy(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_numpy(i) for i in obj]
            return obj

        response_data = {
            "success": True,
            "results": results,
            "shelters": model.get_shelter_locations()
        }
        
        return convert_numpy(response_data)
    except Exception as e:
        print(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analyze-flood-image")
async def analyze_flood_image(image: UploadFile = File(...)):
    """Analyze satellite image using Quantum CNN model"""
    try:
        from model1 import load_model, preprocess_image
        import torch
        import os
        from PIL import Image
        import io
        
        # Save uploaded image temporarily
        temp_path = "temp_upload.jpg"
        contents = await image.read()
        img = Image.open(io.BytesIO(contents))
        
        # Convert to RGB if needed
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Save temporarily
        img.save(temp_path)
        
        # Check if model checkpoint exists
        model_path = "pretrained/model-bell-2.pt"
        if not os.path.exists(model_path):
            # Fallback to simple color-based detection
            img_array = np.array(img.resize((256, 256)))
            r, g, b = img_array[:,:,0], img_array[:,:,1], img_array[:,:,2]
            brightness = (r + g + b) / 3
            water_mask = (b > r) & (b > g) & (brightness < 150)
            dark_mask = brightness < 80
            flood_mask = water_mask | dark_mask
            flood_percentage = (np.sum(flood_mask) / flood_mask.size) * 100
            safe_percentage = 100 - flood_percentage
            is_flood = flood_percentage > 30
            confidence = 95.0 if (flood_percentage > 60 or flood_percentage < 10) else 85.0
            
            # Clean up
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
            return {
                "success": True,
                "model_used": "color-based (fallback)",
                "prediction": {
                    "is_flood": bool(is_flood),
                    "confidence": float(confidence),
                    "flood_percentage": float(flood_percentage),
                    "safe_percentage": float(safe_percentage)
                }
            }
        
        # Load Quantum CNN model
        model = load_model(model_path, device='cpu')
        model.eval()
        
        # Preprocess image
        x = preprocess_image(temp_path, target_size=(64, 64))
        
        # Make prediction
        with torch.no_grad():
            output = model(x)
            probabilities = torch.softmax(output, dim=1)
            predicted_class = torch.argmax(probabilities, dim=1).item()
            confidence = probabilities[0, predicted_class].item() * 100
        
        # Class 0 = flood, Class 1 = no flood
        is_flood = (predicted_class == 0)
        flood_percentage = probabilities[0, 0].item() * 100
        safe_percentage = probabilities[0, 1].item() * 100
        
        # Clean up
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        return {
            "success": True,
            "model_used": "quantum-cnn",
            "prediction": {
                "is_flood": bool(is_flood),
                "confidence": float(confidence),
                "flood_percentage": float(flood_percentage),
                "safe_percentage": float(safe_percentage)
            }
        }
        
    except Exception as e:
        # Clean up on error
        if os.path.exists("temp_upload.jpg"):
            os.remove("temp_upload.jpg")
        raise HTTPException(status_code=500, detail=f"Image analysis failed: {str(e)}")

if __name__ == "__main__":
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
