[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/ACS5CvBy)
# Prometheus + Grafana Lab

---

# 📁 **Project Structure**

```
prometheus-grafana-lab-mmasabalvi/
│
├── app/
│   └── python-exporter/
│        ├── app.py               # FastAPI ML server + Prometheus exporter
│        ├── requirements.txt
│        └── Dockerfile
│
├── data_ingestion/
│   ├── fetch_records.py
│   ├── detect_schema_changes.py
│   ├── ingestion_manager.py
│   └── data/
│       ├── raw_records.csv       # Saved ingested data
│       └── schema_state.json
│
├── model/
│   ├── preprocess.py
│   ├── train.py
│   ├── retrain.py
│   ├── model.pkl                 # Trained sklearn model
│   └── metrics.json              # Accuracy info
│
├── prometheus/
│   ├── prometheus.yml
│   ├── alert_rules.yml
│   └── recording_rules.yml
│
├── grafana/
│   └── provisioning/
│        ├── datasources/
│        └── dashboards/
│
├── alertmanager/
│   ├── alertmanager.yml
│   └── templates/
│
├── docker-compose.yml
└── README.md
```

---

# 🟦 **1. Data Ingestion**

### 📌 Data Lake URL

The system fetches batches of records from:

```
http://149.40.228.124:6500/records
```

### 📌 Ingestion features

* Saves data to `raw_records.csv`
* Detects:

  * **Added features**
  * **Removed features**
* Detects **503 Service Unavailable**
* Tracks latency

### ▶️ Run ingestion

```
python -m data_ingestion.ingestion_manager
```

Expected output:

```
Fetched 10 records ...
Features ADDED: [...]
Appended 10 records to raw_records.csv
```

---

# 🟩 **2. Model Training**

### ✔ Steps

* Reads `raw_records.csv`
* Preprocesses dataset
* Trains RandomForestClassifier
* Stops when accuracy ≥ 0.8
* Saves:

  * `model/model.pkl`
  * `model/metrics.json`

### ▶️ Run training

```
python -m model.preprocess
python -m model.train
```

Output example:

```
[TRY 1/5] accuracy = 1.0
Saved model to model.pkl
Saved metrics.json
```

---

# 🟧 **3. ML API (FastAPI)**

Your ML model is exposed via a public API.

### Start locally:

```
uvicorn app.python-exporter.app:app --host 0.0.0.0 --port 8000
```

### 📌 Endpoints

| Endpoint   | Description                                    |
| ---------- | ---------------------------------------------- |
| `/`        | Health check                                   |
| `/predict` | Accepts features and returns model predictions |
| `/metrics` | Prometheus metrics                             |

---

## 🔹 **3.1 Predict Endpoint**

### Example Request

```json
{
  "features": [2.0, 2.3]
}
```

### Example Response

```json
{
  "predictions": [1],
  "n_samples": 1
}
```

---

## 🔹 **3.2 Metrics Endpoint (Prometheus)**

```
http://localhost:8000/metrics
```

Metrics include:

* `model_accuracy`
* `records_processed_total`
* `retrain_count_total`
* `distribution_drift_detected`
* `feature_added`
* `feature_removed`
* `datalake_unavailable`
* `response_delay_seconds`

---

# 🟫 **4. Docker Deployment**

### Build image (from project root)

```
docker build -t mlops-model -f app/python-exporter/Dockerfile .
```

### Run container

```
docker run -d -p 8000:8000 --name mlops-model mlops-model
```

Test locally:

* Health → [http://localhost:8000/](http://localhost:8000/)
* Predict → [http://localhost:8000/predict](http://localhost:8000/predict)
* Metrics → [http://localhost:8000/metrics](http://localhost:8000/metrics)

---

# 🟦 **5. AWS Deployment (EC2)**

You deployed your ML API to:

```
http://13.60.34.63/
```

### SSH into EC2

```
ssh -i <your-key>.pem ubuntu@13.60.34.63
```

### Install Docker

```
sudo apt update
sudo apt install -y docker.io
sudo systemctl enable docker
```

### Clone repo

```
git clone <your-repo> mlops
cd mlops
```

### Build on EC2 (fast because AWS internet is fast)

```
docker build -t mlops-model -f app/python-exporter/Dockerfile .
```

### Run

```
docker run -d -p 80:8000 --name mlops-model mlops-model
```

### AWS Live URLs

| Function | URL                                                      |
| -------- | -------------------------------------------------------- |
| Health   | [http://13.60.34.63/](http://13.60.34.63/)               |
| Predict  | [http://13.60.34.63/predict](http://13.60.34.63/predict) |
| Metrics  | [http://13.60.34.63/metrics](http://13.60.34.63/metrics) |

---

# 🟥 **6. Monitoring Stack (Prometheus, Grafana, Alertmanager)**

All services run through **docker-compose** at the root.

### Start full monitoring stack

```
docker compose down
docker compose up -d
```

---

# 🟦 **6.1 Prometheus**

### URL

```
http://localhost:9090
```

### Check targets

```
http://localhost:9090/targets
```

You will see:

* Prometheus → UP
* Node Exporter → UP
* ML Model on EC2 → UP

---

# 🟩 **6.2 Grafana**

### URL

```
http://localhost:3000
```

### Login

```
User: admin
Pass: admin
```

### Prometheus Datasource

```
URL: http://prometheus:9090
```

### Dashboard Panels

Created dashboards include:

* Model Accuracy (`model_accuracy`)
* Requests per second (`rate(records_processed_total[5m])`)
* p95 latency (`histogram_quantile(...)`)
* Datalake unavailability
* Feature added/removed counters
* Drift detection flags

---

# 🟥 **6.3 Alertmanager**

### URL

```
http://localhost:9093
```

Alert rules defined in:

```
prometheus/alert_rules.yml
```

Slack integration configured in:

```
alertmanager/alertmanager.yml
```

Slack webhook is configurable.

---

# 🔥 **7. Full System Access Summary**

| Component        | URL                                |
| ---------------- | ---------------------------------- |
| **ML API (EC2)** | `http://13.60.34.63/`              |
| Predict          | `http://13.60.34.63/predict`       |
| Metrics          | `http://13.60.34.63/metrics`       |
| **Prometheus**   | `http://localhost:9090`            |
| Targets          | `http://localhost:9090/targets`    |
| Graph            | `http://localhost:9090/graph`      |
| **Grafana**      | `http://localhost:3000`            |
| Dashboards       | `http://localhost:3000/dashboards` |
| **Alertmanager** | `http://localhost:9093`            |

---

# 🎯 **Current Completion Status**

| Component           | Status                              |
| ------------------- | ----------------------------------- |
| Data Ingestion      | ✅ Complete                          |
| Model Training      | ✅ Complete                          |
| FastAPI Server      | ✅ Complete                          |
| Dockerized Model    | ✅ Complete                          |
| AWS Deployment      | ✅ Live                              |
| Prometheus Scraping | ✅ ML model up                       |
| Grafana Dashboard   | ✅ Custom panels added               |
| Alertmanager        | ⚠️ Ready, waiting for Slack webhook |

---


