# Quantum-Enhanced Flood Response Dashboard - Project Summary

## 🎯 What This Project Does

This is a **web-based dashboard** for flood disaster management in Pakistan. It helps authorities:

1. **Predict flood risks** in different regions
2. **Optimize evacuation shelter placement** using quantum-inspired algorithms
3. **Visualize flood mapping** from satellite data

---

## 🏗️ Project Structure

```
flood_demo_app/
├── app.py                  # Backend server (FastAPI)
├── model.py                # QAOA optimization algorithm
├── requirements.txt        # Python dependencies
├── templates/
│   └── index.html         # Main dashboard page
├── static/
│   ├── css/
│   │   └── styles.css     # Dashboard styling
│   ├── js/
│   │   └── script.js      # Frontend logic
│   └── image/
│       └── logo.png       # Logo
```

---

## 🔧 How It Works

### **Backend (Python + FastAPI)**

#### 1. **app.py** - The Web Server

- **Framework**: FastAPI
- **Port**: Runs on `http://127.0.0.1:8000`
- **Main Route**: `/api/optimize` (POST)
  - Receives: Region name, number of shelters
  - Returns: Optimized shelter locations, coverage %, execution time

#### 2. **model.py** - The Brain (QAOA Algorithm)

- **Class**: `FloodShelterQAOA`
- **What it does**:
  1. Takes a 6x6 grid representing an area
  2. Each cell has:
     - **Population data** (in millions)
     - **Flood risk score** (0-1, where 1 = very high risk)
  3. Finds the best locations to place shelters

- **Optimization Goals**:
  - ✅ Place exactly K shelters (user-defined, 2-10)
  - ✅ Only in **safe zones** (risk ≤ 0.55)
  - ✅ No two shelters adjacent to each other
  - ✅ Maximize population coverage (each shelter covers 3x3 area)

- **Algorithm**: Uses **Quantum-Approximate Optimization Algorithm (QAOA)** concepts
  - Simplified version using `scipy.optimize`
  - Evaluates multiple solutions
  - Picks the one with best coverage

---

### **Frontend (HTML + CSS + JavaScript)**

#### **3 Main Sections**

##### **Section 1: Flood Prediction**

- **Purpose**: Analyze flood risk for selected region
- **User Action**:
  1. Select region (Punjab, Balochistan, Sindh, etc.)
  2. Click "Run Flood Risk Analysis"
- **Output**: Shows risk level (HIGH/MODERATE) with visual meter

##### **Section 2: Evacuation Shelter Placement** ⭐

- **Purpose**: Optimize shelter locations using AI
- **User Action**:
  1. Must select region first (from Section 1)
  2. Choose number of shelters (2-10)
  3. Click "Optimize Shelter Locations"
- **What Happens**:
  - Frontend sends request to `/api/optimize`
  - Backend runs QAOA algorithm
  - Returns optimized shelter positions
- **Output**:
  - Coverage percentage
  - Execution time
  - Number of shelters placed
  - Shelter coordinates (in console)

##### **Section 3: Flood Mapping**

- **Purpose**: Visualize satellite imagery analysis
- **Shows**: Before/after comparison of flood classification

---

## 🔄 Complete User Flow

```
1. User opens http://127.0.0.1:8000
   ↓
2. Selects region (e.g., "Punjab - D.G. Khan")
   ↓
3. Clicks "Run Flood Risk Analysis"
   → Shows: "HIGH RISK DETECTED - 85%"
   ↓
4. Scrolls to Section 2
   ↓
5. Selects number of shelters (e.g., 6)
   ↓
6. Clicks "Optimize Shelter Locations"
   ↓
7. Backend generates random grid data for that region
   ↓
8. QAOA algorithm runs (~5-10 seconds)
   ↓
9. Returns optimal shelter positions
   ↓
10. Dashboard shows:
    - Coverage: 82.3%
    - Execution Time: 7.234s
    - Shelters Placed: 6
```

---

## 🧮 Technical Details

### **QAOA Algorithm Workflow**

```python
1. Input: population_grid (6x6), risk_grid (6x6), num_shelters
   ↓
2. Identify safe zones (risk ≤ 0.55)
   ↓
3. For each candidate solution:
   - Check constraints:
     ✓ Exactly K shelters
     ✓ All in safe zones
     ✓ No adjacent shelters
   - Calculate coverage (population within 3x3 radius)
   ↓
4. Optimize using scipy.minimize (Nelder-Mead)
   ↓
5. Return best solution with highest coverage
```

### **Key Constraints**

| Constraint   | Description                        | Penalty if Violated |
| ------------ | ---------------------------------- | ------------------- |
| Exact Count  | Must place exactly K shelters      | 1000                |
| Safe Zones   | All shelters in risk ≤ 0.55 areas  | 500 per violation   |
| No Adjacency | No two shelters next to each other | 300                 |
| Coverage     | Aim for >80% population coverage   | Bonus if achieved   |

---

## 📦 Dependencies

```txt
fastapi          # Web framework
uvicorn          # ASGI server
jinja2           # HTML templating
python-multipart # Form data handling
pydantic         # Data validation
numpy            # Numerical computing
joblib           # Model serialization
scipy            # Optimization algorithms
```

---

## 🚀 How to Run

### **1. Install Dependencies**

```bash
pip install -r requirements.txt
```

### **2. Start Server**

```bash
python app.py
```

### **3. Open Browser**

```
http://127.0.0.1:8000
```

---

## 🎨 UI Features

- **Modern Design**: Glassmorphism, gradients, smooth animations
- **Responsive**: Works on different screen sizes
- **Real-time Updates**: Loading spinners, progress meters
- **Pakistan-Specific**: Regions like Punjab, Balochistan, Sindh, Chenab
- **Interactive**: Dynamic shelter count selection

---

## 🔑 Key Files Explained

### **app.py**

```python
# Main API endpoint
@app.post("/api/optimize")
async def optimize(request: OptimizationRequest):
    # 1. Get user inputs (region, num_shelters)
    # 2. Generate/load grid data
    # 3. Run QAOA model
    # 4. Convert numpy types to JSON
    # 5. Return results
```

### **model.py**

```python
class FloodShelterQAOA:
    def solve(self):
        # 1. Flatten grids
        # 2. Define safe zones
        # 3. Run optimization
        # 4. Calculate coverage
        # 5. Return solution
```

### **script.js**

```javascript
// Section 1: Flood Prediction
predictBtn.click → Show risk analysis

// Section 2: Shelter Optimization
optimizeBtn.click →
  1. Validate location selected
  2. Validate shelter count (2-10)
  3. Call /api/optimize
  4. Display results
```

---

## 🎯 Real-World Application

This dashboard can be used by:

- **Disaster Management Authorities** (NDMA, PDMA)
- **Emergency Response Teams**
- **Government Planning Departments**
- **NGOs working in flood relief**

### **Benefits**:

✅ **Data-Driven Decisions**: Uses AI to optimize shelter placement  
✅ **Fast**: Results in seconds  
✅ **Flexible**: Adjustable shelter count based on resources  
✅ **Safe**: Ensures shelters are in low-risk zones  
✅ **Efficient**: Maximizes population coverage

---

## 📊 Example Output

```json
{
  "success": true,
  "results": {
    "coverage_percent": 87.4,
    "execution_time": 6.832,
    "constraints_satisfied": 4
  },
  "shelters": [
    {
      "row": 0,
      "col": 2,
      "population": 8.5,
      "flood_risk": 0.32,
      "coordinates": { "lat": 31.0, "lon": 74.2 }
    }
    // ... more shelters
  ]
}
```

---

## 🔮 Future Enhancements

- 🗺️ **Real Map Integration**: Google Maps/OpenStreetMap
- 📡 **Live Satellite Data**: Real-time flood monitoring
- 💾 **Database**: Store historical optimization results
- 📱 **Mobile App**: React Native/Flutter version
- 🌐 **Multi-language**: Urdu support
- 📊 **Advanced Analytics**: Charts, graphs, reports

---

## 📝 Summary

This project combines **quantum-inspired optimization** with **modern web technologies** to solve a real-world problem: **optimal evacuation shelter placement during floods**. It's fast, user-friendly, and provides actionable insights for disaster management in Pakistan.

**Tech Stack**: Python (FastAPI, NumPy, SciPy) + HTML/CSS/JavaScript  
**Algorithm**: QAOA (Quantum Approximate Optimization Algorithm)  
**Purpose**: Save lives through better disaster preparedness 🌊🏠
