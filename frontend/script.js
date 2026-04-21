const API_BASE_URL = "http://127.0.0.1:8000";

const loginView = document.getElementById("loginView");
const appView = document.getElementById("appView");
const loginForm = document.getElementById("loginForm");
const loginMessage = document.getElementById("loginMessage");
const logoutBtn = document.getElementById("logoutBtn");

const form = document.getElementById("predictionForm");
const messageDiv = document.getElementById("message");
const resultDiv = document.getElementById("result");
const loadHistoryBtn = document.getElementById("loadHistoryBtn");
const historyTableBody = document.querySelector("#historyTable tbody");
const locationSuggestions = document.getElementById("locationSuggestions");
const cropSuggestions = document.getElementById("cropSuggestions");
const soilSuggestions = document.getElementById("soilSuggestions");
const areaSuggestions = document.getElementById("areaSuggestions");
const tabButtons = document.querySelectorAll(".tab-btn");
const tabPanels = document.querySelectorAll(".tab-panel");

function fillDatalist(datalistEl, values) {
  datalistEl.innerHTML = "";
  values.forEach((value) => {
    const option = document.createElement("option");
    option.value = value;
    datalistEl.appendChild(option);
  });
}

async function loadInputSuggestions() {
  try {
    const response = await fetch(`${API_BASE_URL}/options`);
    const data = await response.json();
    if (!response.ok) {
      throw new Error("Failed to load suggestions.");
    }

    fillDatalist(locationSuggestions, data.locations || []);
    fillDatalist(cropSuggestions, data.crops || []);
    fillDatalist(soilSuggestions, data.soils || []);
    fillDatalist(areaSuggestions, (data.areas || []).map((item) => String(item)));
  } catch (error) {
    // Non-blocking: app continues even if suggestions are unavailable.
    console.warn("Suggestion load error:", error.message);
  }
}

function showApp() {
  loginView.classList.add("hidden");
  appView.classList.remove("hidden");
}

function showLogin() {
  appView.classList.add("hidden");
  loginView.classList.remove("hidden");
}

loginForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const username = document.getElementById("username").value.trim();
  const password = document.getElementById("password").value.trim();

  // Simple demo login (beginner-friendly). Replace with backend auth in production.
  if (username === "admin" && password === "admin123") {
    localStorage.setItem("isLoggedIn", "true");
    loginMessage.textContent = "";
    loginForm.reset();
    showApp();
  } else {
    loginMessage.textContent = "Invalid username or password.";
  }
});

logoutBtn.addEventListener("click", () => {
  localStorage.removeItem("isLoggedIn");
  showLogin();
});

if (localStorage.getItem("isLoggedIn") === "true") {
  showApp();
} else {
  showLogin();
}

loadInputSuggestions();

function switchTab(tabId) {
  tabPanels.forEach((panel) => {
    panel.classList.toggle("active", panel.id === tabId);
  });

  tabButtons.forEach((button) => {
    button.classList.toggle("active", button.dataset.tab === tabId);
  });
}

tabButtons.forEach((button) => {
  button.addEventListener("click", () => {
    switchTab(button.dataset.tab);
  });
});

const yieldCtx = document.getElementById("yieldChart").getContext("2d");
const yieldChart = new Chart(yieldCtx, {
  type: "bar",
  data: {
    labels: ["Predicted Yield"],
    datasets: [
      {
        label: "Yield (tons/ha)",
        data: [0],
        backgroundColor: ["rgba(37, 99, 235, 0.7)"],
        borderColor: ["rgba(30, 64, 175, 1)"],
        borderWidth: 1,
      },
    ],
  },
  options: {
    responsive: true,
    scales: {
      y: {
        beginAtZero: true,
      },
    },
  },
});

const historyCtx = document.getElementById("historyChart").getContext("2d");
const historyChart = new Chart(historyCtx, {
  type: "bar",
  data: {
    labels: [],
    datasets: [
      {
        label: "Yield History (tons/ha)",
        data: [],
        backgroundColor: "rgba(22, 163, 74, 0.7)",
        borderColor: "rgba(21, 128, 61, 1)",
        borderWidth: 1,
      },
    ],
  },
  options: {
    responsive: true,
    scales: {
      y: {
        beginAtZero: true,
      },
    },
  },
});

function showMessage(text, isError = false) {
  messageDiv.style.display = "block";
  messageDiv.className = `result-card ${isError ? "error" : ""}`;
  messageDiv.textContent = text;
}

function updateResult(data) {
  resultDiv.style.display = "block";
  document.getElementById("predicted_yield").textContent = data.predicted_yield;
  document.getElementById("temperature").textContent = data.temperature;
  document.getElementById("rainfall").textContent = data.rainfall;
  document.getElementById("humidity").textContent = data.humidity;
  document.getElementById("recommended_crops").textContent = data.recommended_crops.join(", ");
  document.getElementById("recommendation_basis").textContent = data.recommendation_basis || "N/A";
  document.getElementById("fertilizer").textContent = data.fertilizer_suggestion;

  yieldChart.data.datasets[0].data = [data.predicted_yield];
  yieldChart.update();
}

function updateHistoryChart(records) {
  // Show the latest 10 records in chronological order for easy reading.
  const latestRecords = records.slice(-10);

  const labels = latestRecords.map((entry) => {
    const crop = entry.input?.crop || "crop";
    const time = entry.timestamp ? new Date(entry.timestamp).toLocaleTimeString() : "time";
    return `${crop} (${time})`;
  });

  const yields = latestRecords.map((entry) => entry.output?.predicted_yield || 0);

  historyChart.data.labels = labels;
  historyChart.data.datasets[0].data = yields;
  historyChart.update();
}

async function loadHistoryData() {
  const response = await fetch(`${API_BASE_URL}/history`);
  const records = await response.json();
  if (!response.ok) {
    throw new Error("Could not fetch history.");
  }
  return records;
}

function updateHistoryTable(records) {
  historyTableBody.innerHTML = "";
  records
    .slice()
    .reverse()
    .forEach((entry) => {
      const row = document.createElement("tr");
      row.innerHTML = `
        <td>${entry.timestamp || ""}</td>
        <td>${entry.input?.location || ""}</td>
        <td>${entry.input?.crop || ""}</td>
        <td>${entry.input?.soil_type || ""}</td>
        <td>${entry.input?.area || ""}</td>
        <td>${entry.output?.predicted_yield || ""}</td>
      `;
      historyTableBody.appendChild(row);
    });
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const payload = {
    location: document.getElementById("location").value.trim(),
    crop: document.getElementById("crop").value.trim().toLowerCase(),
    soil_type: document.getElementById("soil_type").value.trim().toLowerCase(),
    area: parseFloat(document.getElementById("area").value),
  };

  try {
    showMessage("Predicting yield...");

    const response = await fetch(`${API_BASE_URL}/predict`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Prediction failed");
    }

    updateResult(data);
    showMessage("Prediction completed successfully.");
    switchTab("resultPanel");
    // Refresh history chart/table after each successful prediction.
    const records = await loadHistoryData();
    updateHistoryTable(records);
    updateHistoryChart(records);
  } catch (error) {
    showMessage(`Error: ${error.message}`, true);
  }
});

loadHistoryBtn.addEventListener("click", async () => {
  try {
    const records = await loadHistoryData();
    updateHistoryTable(records);
    updateHistoryChart(records);
    showMessage("History loaded successfully.");
    switchTab("historyPanel");
  } catch (error) {
    showMessage(`History error: ${error.message}`, true);
  }
});
