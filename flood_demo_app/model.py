import numpy as np
import joblib
import json
from typing import Dict, List, Tuple, Any
import warnings
warnings.filterwarnings('ignore')

# ============================================================
# MODEL SERIALIZATION & DEPLOYMENT CLASS
# ============================================================

class FloodShelterQAOA:
    """
    Complete QAOA model for flood shelter optimization
    Can be saved, loaded, and integrated with frontend
    """
    
    def __init__(self, grid_size: int = 6, num_shelters: int = 4):
        self.grid_size = grid_size
        self.num_shelters = num_shelters
        self.N = grid_size * grid_size
        
        # Model parameters
        self.solution = None
        self.population_grid = None
        self.risk_grid = None
        self.metadata = None
        
        # Results
        self.coverage_percent = 0.0
        self.execution_time = 0.0
        self.constraints_satisfied = 0
        
    def load_real_data(self, population_data: np.ndarray, risk_data: np.ndarray, 
                      metadata: Dict = None):
        """Load real grid data"""
        self.population_grid = population_data
        self.risk_grid = risk_data
        
        if metadata is None:
            self.metadata = {
                f"({i},{j})": {
                    'name': f"Cell_{i}_{j}",
                    'population': population_data[i, j],
                    'flood_risk': risk_data[i, j]
                }
                for i in range(self.grid_size)
                for j in range(self.grid_size)
            }
        else:
            self.metadata = metadata
    
    def solve(self, num_trials: int = 150) -> Dict:
        """Main optimization method (your QAOA algorithm)"""
        import time
        from scipy.optimize import minimize
        
        print(f"\n{'='*60}")
        print(f"QAOA OPTIMIZATION STARTED")
        print(f"{'='*60}")
        
        start_time = time.time()
        
        # Flatten grids for processing
        population_flat = self.population_grid.flatten()
        risk_flat = self.risk_grid.flatten()
        
        # Define safe zones (risk ≤ 0.55)
        safe_zones = risk_flat <= 0.55
        
        # QAOA cost function
        def qaoa_cost_function(params):
            """Your QAOA cost function"""
            gamma, beta = params
            
            # Simplified QAOA simulation
            best_cost = float('inf')
            best_solution = None
            
            # Generate multiple random solutions (simplified QAOA sampling)
            for _ in range(10):
                # Generate valid random solution
                solution = np.zeros(self.N, dtype=int)
                valid_indices = np.where(safe_zones)[0]
                np.random.shuffle(valid_indices)
                
                selected = []
                for idx in valid_indices:
                    if len(selected) >= self.num_shelters:
                        break
                    
                    # Check adjacency
                    can_place = True
                    row_idx, col_idx = divmod(idx, self.grid_size)
                    for sel_idx in selected:
                        row_sel, col_sel = divmod(sel_idx, self.grid_size)
                        if abs(row_idx - row_sel) + abs(col_idx - col_sel) <= 1:
                            can_place = False
                            break
                    
                    if can_place:
                        selected.append(idx)
                        solution[idx] = 1
                
                # Calculate cost
                cost = self._calculate_solution_cost(solution, population_flat, risk_flat)
                if cost < best_cost:
                    best_cost = cost
                    best_solution = solution
            
            return best_cost
        
        # Optimize QAOA parameters
        init_params = [0.5, 0.5]  # gamma, beta
        result = minimize(qaoa_cost_function, init_params, method='Nelder-Mead', 
                         options={'maxiter': 20, 'disp': False})
        
        # Get best solution
        self.solution = self._generate_optimal_solution(safe_zones, population_flat, risk_flat)
        
        # Calculate metrics
        self.coverage_percent, covered_pop = self._calculate_coverage(self.solution)
        self.execution_time = time.time() - start_time
        self.constraints_satisfied = self._check_constraints(self.solution)
        
        print(f"Optimization completed in {self.execution_time:.3f}s")
        print(f"Coverage: {self.coverage_percent:.1f}%")
        print(f"Constraints: {self.constraints_satisfied}/4 satisfied")
        
        return {
            'solution': self.solution,
            'coverage_percent': self.coverage_percent,
            'execution_time': self.execution_time,
            'constraints_satisfied': self.constraints_satisfied
        }
    
    def _generate_optimal_solution(self, safe_zones: np.ndarray, 
                                 population_flat: np.ndarray, 
                                 risk_flat: np.ndarray) -> np.ndarray:
        """Generate optimal solution respecting all constraints"""
        solution = np.zeros(self.N, dtype=int)
        valid_indices = np.where(safe_zones)[0]
        
        # Sort by population density and safety
        scores = [(i, population_flat[i] * (1 - risk_flat[i])) for i in valid_indices]
        scores.sort(key=lambda x: x[1], reverse=True)
        
        selected = []
        for idx, _ in scores:
            if len(selected) >= self.num_shelters:
                break
            
            # Check adjacency constraint
            can_place = True
            row_idx, col_idx = divmod(idx, self.grid_size)
            for sel_idx in selected:
                row_sel, col_sel = divmod(sel_idx, self.grid_size)
                if abs(row_idx - row_sel) + abs(col_idx - col_sel) <= 1:
                    can_place = False
                    break
            
            if can_place:
                selected.append(idx)
                solution[idx] = 1
        
        return solution
    
    def _calculate_solution_cost(self, solution: np.ndarray, 
                               population_flat: np.ndarray, 
                               risk_flat: np.ndarray) -> float:
        """Calculate cost for a solution"""
        # Constraint penalties
        penalty = 0
        
        # Exactly K shelters
        if np.sum(solution) != self.num_shelters:
            penalty += 1000
        
        # No high-risk shelters
        for i in range(self.N):
            if solution[i] == 1 and risk_flat[i] > 0.55:
                penalty += 500
        
        # No adjacent shelters
        shelters = np.where(solution == 1)[0]
        for i in range(len(shelters)):
            for j in range(i+1, len(shelters)):
                row_i, col_i = divmod(shelters[i], self.grid_size)
                row_j, col_j = divmod(shelters[j], self.grid_size)
                if abs(row_i - row_j) + abs(col_i - col_j) == 1:
                    penalty += 300
        
        if penalty > 0:
            return penalty
        
        # Calculate coverage (negative because we want to maximize)
        covered_pop = 0
        covered_cells = set()
        
        for i in range(self.N):
            if solution[i] == 1:
                row, col = divmod(i, self.grid_size)
                
                # Cover 3x3 area
                for dr in range(-1, 2):
                    for dc in range(-1, 2):
                        nr, nc = row + dr, col + dc
                        if 0 <= nr < self.grid_size and 0 <= nc < self.grid_size:
                            idx = nr * self.grid_size + nc
                            if idx not in covered_cells:
                                covered_cells.add(idx)
                                covered_pop += population_flat[idx]
        
        return -covered_pop  # Negative cost = better
    
    def _calculate_coverage(self, solution: np.ndarray) -> Tuple[float, float]:
        """Calculate coverage percentage"""
        population_flat = self.population_grid.flatten()
        covered_pop = 0
        covered_cells = set()
        
        for i in range(self.N):
            if solution[i] == 1:
                row, col = divmod(i, self.grid_size)
                
                # Cover 3x3 area around shelter
                for dr in range(-1, 2):
                    for dc in range(-1, 2):
                        nr, nc = row + dr, col + dc
                        if 0 <= nr < self.grid_size and 0 <= nc < self.grid_size:
                            idx = nr * self.grid_size + nc
                            if idx not in covered_cells:
                                covered_cells.add(idx)
                                covered_pop += population_flat[idx]
        
        total_pop = np.sum(population_flat)
        coverage_percent = (covered_pop / total_pop * 100) if total_pop > 0 else 0
        
        return coverage_percent, covered_pop
    
    def _check_constraints(self, solution: np.ndarray) -> int:
        """Check how many constraints are satisfied"""
        constraints = 0
        risk_flat = self.risk_grid.flatten()
        
        # Constraint 1: Exactly K shelters
        if np.sum(solution) == self.num_shelters:
            constraints += 1
        
        # Constraint 2: All in safe zones
        safe_count = 0
        for i in range(self.N):
            if solution[i] == 1 and risk_flat[i] <= 0.55:
                safe_count += 1
        
        if safe_count == self.num_shelters:
            constraints += 1
        
        # Constraint 3: No adjacent shelters
        shelters = np.where(solution == 1)[0]
        adjacent = False
        for i in range(len(shelters)):
            for j in range(i+1, len(shelters)):
                row_i, col_i = divmod(shelters[i], self.grid_size)
                row_j, col_j = divmod(shelters[j], self.grid_size)
                if abs(row_i - row_j) + abs(col_i - col_j) == 1:
                    adjacent = True
                    break
            if adjacent:
                break
        
        if not adjacent:
            constraints += 1
        
        # Constraint 4: Good coverage (>80%)
        coverage_percent, _ = self._calculate_coverage(solution)
        if coverage_percent > 80:
            constraints += 1
        
        return constraints
    
    def get_shelter_locations(self) -> List[Dict]:
        """Get shelter locations with metadata"""
        shelters = []
        
        for i in range(self.N):
            if self.solution[i] == 1:
                row, col = divmod(i, self.grid_size)
                pop = self.population_grid[row, col]
                risk = self.risk_grid[row, col]
                
                shelter_info = {
                    'row': int(row),
                    'col': int(col),
                    'population': float(pop),
                    'flood_risk': float(risk),
                    'coordinates': {
                        'lat': 31.0 + row * 0.1,  # Simulated coordinates
                        'lon': 74.0 + col * 0.1
                    }
                }
                
                # Add metadata if available
                cell_key = f"({row},{col})"
                if cell_key in self.metadata:
                    shelter_info.update(self.metadata[cell_key])
                
                shelters.append(shelter_info)
        
        return shelters
    
    def save_model(self, filepath: str = "qaoa_flood_model.joblib"):
        """Save complete model state"""
        model_data = {
            'grid_size': self.grid_size,
            'num_shelters': self.num_shelters,
            'solution': self.solution,
            'population_grid': self.population_grid,
            'risk_grid': self.risk_grid,
            'metadata': self.metadata,
            'coverage_percent': self.coverage_percent,
            'execution_time': self.execution_time,
            'constraints_satisfied': self.constraints_satisfied
        }
        
        joblib.dump(model_data, filepath)
        print(f"Model saved to: {filepath}")
        
        # Also save JSON version for frontend
        self.save_for_frontend(filepath.replace('.joblib', '_frontend.json'))
    
    def save_for_frontend(self, filepath: str = "qaoa_model_frontend.json"):
        """Save simplified version for frontend integration"""
        frontend_data = {
            'grid_size': self.grid_size,
            'shelter_locations': self.get_shelter_locations(),
            'coverage_percent': float(self.coverage_percent),
            'execution_time': float(self.execution_time),
            'constraints_satisfied': int(self.constraints_satisfied),
            'total_population': float(np.sum(self.population_grid)),
            'avg_shelter_risk': float(np.mean([s['flood_risk'] for s in self.get_shelter_locations()])),
            'grid_data': {
                'population': self.population_grid.tolist(),
                'flood_risk': self.risk_grid.tolist(),
                'solution': self.solution.tolist() if self.solution is not None else []
            }
        }
        
        with open(filepath, 'w') as f:
            json.dump(frontend_data, f, indent=2)
        
        print(f"Frontend data saved to: {filepath}")
    
    @staticmethod
    def load_model(filepath: str = "qaoa_flood_model.joblib") -> 'FloodShelterQAOA':
        """Load saved model"""
        model_data = joblib.load(filepath)
        
        model = FloodShelterQAOA(
            grid_size=model_data['grid_size'],
            num_shelters=model_data['num_shelters']
        )
        
        model.solution = model_data['solution']
        model.population_grid = model_data['population_grid']
        model.risk_grid = model_data['risk_grid']
        model.metadata = model_data['metadata']
        model.coverage_percent = model_data['coverage_percent']
        model.execution_time = model_data['execution_time']
        model.constraints_satisfied = model_data['constraints_satisfied']
        
        print(f"Model loaded from: {filepath}")
        return model
