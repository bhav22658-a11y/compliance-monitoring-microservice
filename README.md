# Compliance Transaction Monitoring Microservice — Python + EKS + Harness

Python microservice that validates financial transactions against configurable RBI/SEBI-style compliance rules, deployed on AWS EKS with Docker/Kubernetes and automated via Harness CI/CD.

---

## Architecture

```
Synthetic Transaction Data (10K records/batch)
        ↓
   Python Microservice (app/monitor.py)
   - Rule engine: validates against thresholds
   - Breach detection < 1.2s per batch
        ↓
   AWS S3 (audit log storage)
   IAM IRSA — credential-free access
        ↓
   PySpark Batch Job (daily aggregation)
   - Flagged transactions → exception report
        ↓
   Snowflake (exception reports + reconciliation)
   - SQL stored procedures
        ↓
   AWS EKS (Kubernetes)
   - Horizontal pod autoscaling
   - Private VPC deployment
        ↓
   Harness CI/CD
   - pytest → Docker build → staging → production gate → auto-rollback
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python |
| Cloud | AWS (EKS, S3, IAM IRSA, VPC) |
| Containerisation | Docker + Kubernetes (EKS) |
| Big Data | PySpark |
| Data Warehouse | Snowflake |
| CI/CD | Harness |
| Testing | pytest (85%+ coverage) |

---

## Project Structure

```
compliance-monitoring-microservice/
├── app/
│   ├── monitor.py              # Core compliance rule engine
│   └── rules.py               # Configurable rule definitions
├── batch/
│   └── pyspark_aggregator.py  # PySpark daily batch job
├── sql/
│   └── snowflake_procedures.sql # Stored procedures + reconciliation
├── tests/
│   └── test_monitor.py        # pytest suite (85%+ coverage)
├── docker/
│   └── Dockerfile             # Containerised microservice
├── k8s/
│   └── deployment.yaml        # EKS Kubernetes deployment manifest
├── requirements.txt
└── README.md
```

---

## Key Results

- Breach detection latency under 1.2s per 10K record batch
- 85%+ pytest coverage with zero false-negatives post bug-fix
- Harness CI/CD: every push triggers full test → build → staging → production gate with automated rollback
- IAM IRSA eliminates static credentials — zero hardcoded secrets across all services
- SQL stored procedures eliminated ~3 hrs/week of manual reconciliation

---

## Setup & Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Generate synthetic transactions + run compliance check
```bash
python app/monitor.py
```

### 3. Run PySpark batch aggregation
```bash
python batch/pyspark_aggregator.py
```

### 4. Run tests
```bash
pytest tests/ -v --tb=short
```

---

## Compliance Rules

Rules are configurable in `app/rules.py`. Default thresholds simulate RBI/SEBI-style limits:

| Rule | Threshold | Action |
|---|---|---|
| Single transaction value | > ₹10,00,000 | FLAG |
| Daily transaction count per account | > 50 | FLAG |
| Transaction velocity (per hour) | > 20 | FLAG |
| Negative transaction amount | Any | FLAG |
