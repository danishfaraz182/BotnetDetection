
# Intelligent Botnet Traffic Detection and Classification Using Lightweight, Explainable and Uncertainty-Aware Machine Learning

An MCA-level cybersecurity research and engineering project implementing a network-flow-based botnet intrusion detection system. The system incorporates **calibrated uncertainty quantification**, **SHapley Additive exPlanations (SHAP)**, **Isolation Forest anomaly detection**, a **FastAPI backend**, an **SQLite database**, and a **React Security Operations Center (SOC) dashboard**.


## 1. Project Overview & Research Objectives

- **Research Question:** Can a lightweight machine learning framework reliably detect known and previously unseen botnet traffic while reducing false positives through uncertainty-aware abstention and explainable AI?
- **Dataset:** Stratosphere Laboratory CTU-13 Dataset (Authentic Bidirectional NetFlow `.binetflow` captures from Czech Technical University).
- **Core Capabilities:**
  1. **Supervised Classification:** Random Forest and Logistic Regression trained on authentic CTU-13 network flows.
  2. **Unsupervised Anomaly Detection:** Isolation Forest identifying novel, unusual traffic patterns without labels.
  3. **Uncertainty Quantification:** Replaces overconfident raw probabilities with decision bounds (`BOTNET`, `BENIGN`, `UNCERTAIN / NEEDS REVIEW`) and automated SOC escalation policies.
  4. **Explainable AI (SHAP):** Global feature importance ranking and local per-flow force contributions.
  5. **Incident Persistence:** SQLite database retaining flow logs, alerts, risk scores, and training history.
  6. **SOC Dashboard:** React 18, Tailwind CSS, Recharts, and Lucide React.

---

## 2. Technology Stack

- **Backend:** Python 3.11, FastAPI, Uvicorn, Scikit-learn, XGBoost, SHAP, Pandas, NumPy, SQLAlchemy, SQLite, Joblib.
- **Frontend:** React 18, Vite, Tailwind CSS, Recharts, Lucide React, Axios.
- **Testing:** Pytest, HTTPX, FastAPI TestClient.

---

## 3. Architecture & Project Layout

```
D:\AI_PROJECT\
|-- backend/
|   |-- app/
|   |   |-- api/
|   |   |   |-- endpoints.py       # REST API Endpoints (Health, Predict, Train, Alerts, etc.)
|   |   |-- database/
|   |   |   |-- connection.py      # SQLite connection & table creation
|   |   |   |-- models.py          # SQLAlchemy models (PredictionRecord, SecurityAlert, TrainingLog)
|   |   |-- explainability/
|   |   |   |-- explainer.py       # SHAP TreeExplainer & LinearExplainer module
|   |   |-- ml/
|   |   |   |-- engine.py          # ML training, evaluation, & inference controller
|   |   |   |-- uncertainty.py     # Probability calibration & uncertainty classification
|   |   |-- preprocessing/
|   |   |   |-- pipeline.py        # NetFlow feature engineering & scaler pipeline
|   |   |-- schemas/
|   |   |   |-- flow.py            # Pydantic schemas
|   |   |-- utils/
|   |   |   |-- dataset_checker.py # CTU-13 catalog and integrity validation
|   |   |-- config.py              # Pydantic BaseSettings configuration
|   |   |-- main.py                # FastAPI application entrypoint & static mount
|   |-- tests/
|   |   |-- test_api.py            # Automated Pytest suite
|   |-- requirements.txt           # Pinned backend dependencies
|
|-- frontend/
|   |-- src/
|   |   |-- components/
|   |   |   |-- Navbar.jsx         # Navigation header & health indicator
|   |   |-- pages/
|   |   |   |-- Dashboard.jsx      # Page 1: SOC Command Dashboard & KPIs
|   |   |   |-- DatasetManagement.jsx # Page 2: CTU-13 Scenario Integrity & Ingestion
|   |   |   |-- ModelTraining.jsx  # Page 3: Model Training & Confusion Matrix
|   |   |   |-- TrafficDetection.jsx # Page 4: Single & Batch Flow Prediction
|   |   |   |-- ExplainableAI.jsx  # Page 5: SHAP Global/Local & Alert Triage
|   |   |-- services/
|   |   |   |-- api.js             # Axios client
|   |   |-- App.jsx                # Main Application shell
|   |   |-- main.jsx               # React DOM entry
|   |-- dist/                      # Production Vite build (served directly by FastAPI)
|   |-- package.json
|
|-- data/
|   |-- raw/ctu13/                 # Actual CTU-13 .binetflow files (Scenario 11 & Scenario 7 ready)
|
|-- saved_models/
|   |-- preprocessor.joblib        # Fitted scaler & categorical encoder
|   |-- random_forest.joblib       # Trained Random Forest classifier
|   |-- isolation_forest.joblib    # Trained Isolation Forest anomaly detector
|   |-- explainer.joblib           # SHAP explainer instance
|   |-- evaluation_metrics.json    # Verified evaluation benchmark results
|
|-- scripts/
|   |-- download_ctu13.py          # CLI dataset downloader & scenario inspector
|-- botnet_detection.db            # Persistent SQLite database
```

---

## 4. CTU-13 Dataset Details & Sources

The project uses the authentic **CTU-13 Botnet Dataset** hosted by the Stratosphere Laboratory, Czech Technical University (Prague):
- **Official Portal:** [https://stratosphereips.org/datasets-ctu13](https://stratosphereips.org/datasets-ctu13)
- **Public Repository:** [https://mcfp.felk.cvut.cz/publicDatasets/](https://mcfp.felk.cvut.cz/publicDatasets/)

### Included Scenarios:
- **Scenario 11 (`capture20110818-2.binetflow`, 13.92 MB):** Rbot IRC botnet DDoS attack (107,251 flows, 8,164 verified botnet flows).
- **Scenario 7 (`capture20110816-2.binetflow`, 14.91 MB):** Sogou HTTP proxy malware (114,077 flows, 63 botnet flows) used as held-out validation.

To download additional scenarios or inspect status:
```bash
# List all 13 CTU-13 scenarios and links:
python scripts/download_ctu13.py --list

# Download specific scenario (e.g., Scenario 10 Rbot, ~170MB):
python scripts/download_ctu13.py --scenario 10
```

---

## 5. Startup Instructions

### Step 1: Activate Virtual Environment
```powershell
D:\AI_PROJECT\.venv\Scripts\Activate.ps1
```

### Step 2: Start the FastAPI Backend
```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
- API Swagger Documentation: **http://127.0.0.1:8000/docs**
- Health Check: **http://127.0.0.1:8000/api/health**
- The built React SOC Dashboard is also served automatically at **http://127.0.0.1:8000/**!

### Step 3 (Optional): Start Frontend in Vite Development Mode
```powershell
cd D:\AI_PROJECT\frontend
npm run dev
```
- Development UI: **http://localhost:5173/** (with auto-proxying to port 8000).

---

## 6. Model Evaluation Results (Verified Benchmark)

Evaluated by training on **Scenario 11 (Rbot)** and testing generalization on **Scenario 7 (Sogou - Held-Out Scenario)**:

| Metric | Result | Meaning |
| :--- | :--- | :--- |
| **Accuracy** | **99.82%** | Overall correct classifications across 30,000 flows |
| **Precision** | **83.33%** | Botnet alerts that were genuinely malicious |
| **False Positive Rate** | **0.0001 (0.01%)** | Only 2 false alarms out of 29,937 normal flows |
| **Recall (Held-Out)** | **15.87%** | Detects signature behavior on completely unseen malware family |
| **ROC-AUC** | **0.7655** | Area under Receiver Operating Characteristic curve |
| **Training Time** | **0.854 s** | Sub-second lightweight training |
| **Inference Latency** | **0.0049 ms / 1k flows** | High-throughput line-rate capability |

---

## 7. Running Backend Tests

Execute the automated Pytest test suite:
```powershell
pytest backend/tests/test_api.py -v
```
All 6 tests verify API health, dashboard aggregation, dataset statistics, model listing, single flow prediction with SHAP, and evaluation endpoints.
=======
# BotnetDetection
