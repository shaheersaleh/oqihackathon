function scrollToSection(sectionId) {
  const element = document.getElementById(sectionId);
  if (element) {
    element.scrollIntoView({ behavior: "smooth" });
  }

  // Update active state in sidebar
  document.querySelectorAll(".sidebar nav li").forEach((item) => {
    item.classList.remove("active");
  });
  event.currentTarget.classList.add("active");
}

document.addEventListener("DOMContentLoaded", () => {
  const predictBtn = document.getElementById("predict-btn");
  const resultBox = document.getElementById("prediction-result");
  const spinner = document.getElementById("spinner");
  const resultText = document.getElementById("result-text");
  const locationSelect = document.getElementById("location-select");

  // Flood Prediction Section (Section 1)
  predictBtn.addEventListener("click", () => {
    if (!locationSelect.value) {
      alert("Please select a region first.");
      return;
    }

    // Update selected region display for Section 2
    const selectedText = locationSelect.options[locationSelect.selectedIndex].text;
    document.getElementById('selected-region-display').textContent = selectedText;

    // Show loading state
    predictBtn.disabled = true;
    predictBtn.innerHTML = '<i class="fas fa-sync fa-spin"></i> Analyzing...';
    resultBox.classList.remove("hidden");
    spinner.classList.remove("hidden");
    resultText.classList.add("hidden");

    // Simulate analysis
    setTimeout(() => {
      spinner.classList.add("hidden");
      resultText.classList.remove("hidden");

      const risk = locationSelect.value.includes("chenab") || locationSelect.value.includes("dgkhan") 
        ? "HIGH RISK DETECTED" : "MODERATE RISK";
      const color = risk === "HIGH RISK DETECTED" ? "#ff4d4d" : "#ffc107";
      const width = risk === "HIGH RISK DETECTED" ? "85%" : "60%";

      document.querySelector(".risk-level").textContent = risk;
      document.querySelector(".risk-level").style.color = color;
      document.querySelector(".meter-fill").style.width = width;
      document.querySelector(".meter-fill").style.background =
        risk === "HIGH RISK DETECTED"
          ? "linear-gradient(90deg, #ff9900, #ff4d4d)"
          : "linear-gradient(90deg, #ffc107, #ffeb3b)";

      predictBtn.disabled = false;
      predictBtn.innerHTML = '<i class="fas fa-bolt"></i> Run Flood Risk Analysis';
    }, 1500);
  });

  // Shelter Placement Section (Section 2)
  const optimizeBtn = document.getElementById("optimize-btn");
  const shelterResultBox = document.getElementById("shelter-result");
  const shelterSpinner = document.getElementById("shelter-spinner");
  const shelterResultText = document.getElementById("shelter-result-text");
  const shelterCountInput = document.getElementById("shelter-count");

  optimizeBtn.addEventListener("click", () => {
    // Check if location is selected first
    if (!locationSelect.value) {
      alert("Please select a region from Section 1 (Flood Prediction) first!");
      return;
    }

    const shelterCount = parseInt(shelterCountInput.value);
    
    // Validate shelter count
    if (shelterCount < 2 || shelterCount > 10) {
      alert("Please select between 2 and 10 shelters.");
      return;
    }

    // Show loading state
    optimizeBtn.disabled = true;
    optimizeBtn.innerHTML = '<i class="fas fa-sync fa-spin"></i> Optimizing...';
    shelterResultBox.classList.remove("hidden");
    shelterSpinner.classList.remove("hidden");
    shelterResultText.classList.add("hidden");

    // Call API
    fetch('/api/optimize', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            region: locationSelect.value,
            num_shelters: shelterCount
        })
    })
    .then(response => response.json())
    .then(data => {
        shelterSpinner.classList.add("hidden");
        shelterResultText.classList.remove("hidden");

        if (data.success) {
            const risk = "OPTIMIZATION COMPLETE";
            const color = "#4caf50";

            document.querySelector("#shelter-result-text .risk-level").textContent = risk;
            document.querySelector("#shelter-result-text .risk-level").style.color = color;
            
            // Update all output fields
            const coverage = data.results.coverage_percent;
            document.getElementById('coverage-value').textContent = `${coverage.toFixed(1)}%`;
            document.getElementById('exec-time-value').textContent = `${data.results.execution_time.toFixed(2)}s`;
            document.getElementById('shelters-count-value').textContent = data.shelters.length;
            document.getElementById('constraints-value').textContent = `${data.results.constraints_satisfied}/4`;
            
            // Update coverage meter
            document.getElementById('shelter-meter-fill').style.width = `${coverage}%`;
            document.getElementById('shelter-meter-fill').style.background = "linear-gradient(90deg, #4caf50, #81c784)";
            
            // Display shelter locations
            const locationsList = document.getElementById('shelter-locations-list');
            locationsList.innerHTML = '<h4 style="margin: 10px 0; color: #333;"><i class="fas fa-map-marker-alt"></i> Shelter Locations:</h4>';
            
            data.shelters.forEach((shelter, index) => {
                const shelterDiv = document.createElement('div');
                shelterDiv.style.cssText = 'background: white; padding: 10px; margin: 5px 0; border-radius: 5px; border-left: 3px solid #4caf50;';
                shelterDiv.innerHTML = `
                    <strong>Shelter ${index + 1}</strong><br>
                    <small>
                        📍 Position: Row ${shelter.row}, Col ${shelter.col} | 
                        👥 Population: ${shelter.population.toFixed(1)}M | 
                        ⚠️ Risk: ${(shelter.flood_risk * 100).toFixed(1)}%
                    </small>
                `;
                locationsList.appendChild(shelterDiv);
            });
            
            console.log("Full Results:", data);
        } else {
             document.querySelector("#shelter-result-text .risk-level").textContent = "ERROR";
             document.querySelector("#shelter-result-text .risk-level").style.color = "red";
        }

        optimizeBtn.disabled = false;
        optimizeBtn.innerHTML = '<i class="fas fa-bolt"></i> Run QAOA Optimization';
    })
    .catch(error => {
        console.error('Error:', error);
        shelterSpinner.classList.add("hidden");
        optimizeBtn.disabled = false;
        optimizeBtn.innerHTML = '<i class="fas fa-bolt"></i> Run QAOA Optimization';
        alert("An error occurred while running the model.");
    });
  });

  // Section 3: Image Upload & Flood Detection
  const imageInput = document.getElementById('satellite-image-input');
  const analyzeImageBtn = document.getElementById('analyze-image-btn');
  const imageAnalysisResult = document.getElementById('image-analysis-result');
  const uploadedImagePreview = document.getElementById('uploaded-image-preview');
  const imageSpinner = document.getElementById('image-spinner');
  const floodPredictionText = document.getElementById('flood-prediction-text');

  // Preview image when selected
  imageInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (event) => {
        uploadedImagePreview.src = event.target.result;
        uploadedImagePreview.style.display = 'block';
      };
      reader.readAsDataURL(file);
    }
  });

  analyzeImageBtn.addEventListener('click', () => {
    const file = imageInput.files[0];
    
    if (!file) {
      alert('Please upload a satellite image first!');
      return;
    }

    // Show loading
    analyzeImageBtn.disabled = true;
    analyzeImageBtn.innerHTML = '<i class="fas fa-sync fa-spin"></i> Analyzing...';
    imageAnalysisResult.classList.remove('hidden');
    imageSpinner.classList.remove('hidden');
    floodPredictionText.classList.add('hidden');

    // Create FormData
    const formData = new FormData();
    formData.append('image', file);

    // Call API
    fetch('/api/analyze-flood-image', {
      method: 'POST',
      body: formData
    })
    .then(response => response.json())
    .then(data => {
      imageSpinner.classList.add('hidden');
      floodPredictionText.classList.remove('hidden');

      if (data.success) {
        const isFlood = data.prediction.is_flood;
        const confidence = data.prediction.confidence;
        const floodPercentage = data.prediction.flood_percentage;
        const safePercentage = data.prediction.safe_percentage;
        const modelUsed = data.model_used || 'unknown';

        // Update UI
        if (isFlood) {
          document.getElementById('flood-icon').textContent = '🌊';
          document.getElementById('flood-status').textContent = 'FLOOD DETECTED';
          document.getElementById('flood-status').style.color = 'var(--danger)';
        } else {
          document.getElementById('flood-icon').textContent = '✅';
          document.getElementById('flood-status').textContent = 'NO FLOOD - SAFE AREA';
          document.getElementById('flood-status').style.color = 'var(--success)';
        }

        document.getElementById('flood-confidence').textContent = `Confidence: ${confidence.toFixed(1)}% | Model: ${modelUsed}`;
        document.getElementById('flood-pixels').textContent = `${floodPercentage.toFixed(1)}%`;
        document.getElementById('safe-pixels').textContent = `${safePercentage.toFixed(1)}%`;
      } else {
        document.getElementById('flood-status').textContent = 'ANALYSIS FAILED';
        document.getElementById('flood-status').style.color = 'var(--danger)';
      }

      analyzeImageBtn.disabled = false;
      analyzeImageBtn.innerHTML = '<i class="fas fa-search"></i> Analyze for Flood Detection';
    })
    .catch(error => {
      console.error('Error:', error);
      imageSpinner.classList.add('hidden');
      analyzeImageBtn.disabled = false;
      analyzeImageBtn.innerHTML = '<i class="fas fa-search"></i> Analyze for Flood Detection';
      alert('An error occurred while analyzing the image.');
    });
  });
});
