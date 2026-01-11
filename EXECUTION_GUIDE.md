# 🚀 PriceSurge-X Complete Execution Guide

## 📋 Table of Contents
1. [First-Time Setup](#first-time-setup)
2. [Running the Complete System](#running-the-complete-system)
3. [Step-by-Step Execution](#step-by-step-execution)
4. [Troubleshooting](#troubleshooting)
5. [Production Deployment](#production-deployment)

---

## 🎯 First-Time Setup

### Prerequisites Checklist
- [ ] Python 3.10 or higher installed
- [ ] Git installed
- [ ] At least 4GB free disk space
- [ ] 8GB+ RAM recommended
- [ ] Docker installed (optional, for containerized deployment)

### Step 1: Clone and Setup

```powershell
# Navigate to your workspace
cd C:\Users\Harshini\OneDrive\Documents\Desktop\mlops

# Verify you're in the right directory
ls Retail-price-mlops

# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# If you get execution policy error, run:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies (this will take 5-10 minutes)
pip install -r requirements.txt

# Install project in editable mode
pip install -e .
```

### Step 2: Verify Installation

```powershell
# Check if packages installed correctly
python -c "import pandas, numpy, duckdb, xgboost, lightgbm, catboost, fastapi, streamlit; print('✅ All packages installed successfully')"

# Check project structure
python -c "from src.utils import config; print('✅ Project configuration loaded')"
```

---

## 🏃 Running the Complete System

### Option A: Quick Start (Recommended for Demo)

```powershell
# Run complete pipeline: Data → Features → Training
python -m src.pipelines

# Expected output:
# ✅ Data ingestion completed (12 datasets)
# ✅ Data validation passed
# ✅ Feature engineering completed (50+ features)
# ⏱️  Total time: ~5-10 minutes
```

### Option B: Using Makefile Commands

```powershell
# Run individual stages
make install   # Install dependencies
make data      # Data ingestion
make validate  # Data validation
make features  # Feature engineering
make train     # Model training

# Start services
make api       # Start FastAPI (http://localhost:8000)
make dashboard # Start Streamlit (http://localhost:8501)
make mlflow    # Start MLflow UI (http://localhost:5000)
```

### Option C: Docker Compose (Easiest)

```powershell
# Start all services at once
docker-compose up -d

# Access:
# - API: http://localhost:8000/docs
# - Dashboard: http://localhost:8501
# - MLflow: http://localhost:5000
# - Grafana: http://localhost:3000
# - Prometheus: http://localhost:9090

# Stop all services
docker-compose down
```

---

## 📊 Step-by-Step Execution

### Stage 1: Data Ingestion (5 minutes)

```powershell
python -m src.data.ingestion
```

**What happens:**
- Generates 12 synthetic Indian market datasets
- Total: ~100,000 records across all datasets
- Saves raw CSVs to `data/raw/`
- Creates DuckDB database at `data/pricing.db`

**Expected output:**
```
📊 Processing: amazon_india_products
✓ Amazon India: 5,000 products generated
📊 Processing: flipkart_products
✓ Flipkart: 4,500 products generated
...
✅ DATA INGESTION COMPLETED SUCCESSFULLY
Total tables created: 12
```

### Stage 2: Data Validation (2 minutes)

```powershell
python -m src.data.validation
```

**What happens:**
- Runs 7 quality checks per dataset
- Checks: nulls, duplicates, data types, ranges, business rules
- Generates validation report

**Expected output:**
```
🔍 Validating: amazon_india_products
✓ amazon_india_products: PASSED all 7 checks
...
✅ Data validation completed successfully
```

### Stage 3: Feature Engineering (3 minutes)

```powershell
python -m src.data.feature_engineering
```

**What happens:**
- Creates 50+ pricing features
- Combines demand, temporal, festival, regional data
- Saves master feature table

**Expected output:**
```
⚙️  Creating demand features...
⚙️  Creating temporal features...
⚙️  Creating festival features...
⚙️  Creating regional features...
⚙️  Creating inventory features...
⚙️  Creating competitor features...
✅ Master feature table created with 50,000 records and 45 features
```

### Stage 4: Model Training (10 minutes)

```powershell
python -m src.models.pricing_model
```

**What happens:**
- Trains XGBoost, LightGBM, CatBoost models
- Creates weighted ensemble
- Logs experiments to MLflow
- Saves production models

**Expected output:**
```
🤖 Training XGBoost...
🤖 Training LightGBM...
🤖 Training CatBoost...
📊 Evaluating ensemble model...
✅ Model Performance:
   RMSE: 145.23
   MAE: 98.45
   R²: 0.923
   MAPE: 3.2%
✅ Model training completed successfully
```

### Stage 5: Start API Service

```powershell
# Start API
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
```

**Test API:**
```powershell
# In a new terminal
curl http://localhost:8000/health

# Or open in browser:
# http://localhost:8000/docs
```

### Stage 6: Start Dashboard

```powershell
# In a new terminal (keep API running)
streamlit run streamlit_app/app.py --server.port 8501
```

**Access dashboard:**
- Open browser: http://localhost:8501
- Navigate through 5 pages:
  1. Home Dashboard
  2. Pricing Dashboard
  3. Demand Analysis
  4. Fairness Monitor
  5. Model Insights

---

## 🧪 Testing the System

### Test 1: API Price Prediction

```python
# test_api.py
import requests
import json

payload = {
    "product_id": "PROD_1234",
    "category": "Electronics",
    "current_price": 25000.0,
    "region": "Mumbai",
    "hour_of_day": 14,
    "day_of_week": 2,
    "is_weekend": False,
    "is_peak_hour": True,
    "is_festival_period": True,
    "festival_intensity": 2.5,
    "stock_level": 50.0,
    "inventory_pressure": 0.8,
    "competitor_price_avg": 24500.0,
    "region_demand_index": 0.85,
    "regional_affordability_score": 0.7,
    "price_elasticity": -1.2
}

response = requests.post(
    "http://localhost:8000/predict",
    json=payload
)

result = response.json()
print(json.dumps(result, indent=2))
```

**Expected output:**
```json
{
  "product_id": "PROD_1234",
  "original_price": 25000.0,
  "recommended_price": 26250.0,
  "price_change_pct": 5.0,
  "price_change_amount": 1250.0,
  "confidence": 0.943,
  "explanation": "Festival demand surge | Low inventory levels",
  "fairness_checks": {
    "price_change_within_limits": true,
    "regional_fairness": true,
    "affordability_check": true
  },
  "timestamp": "2024-01-15T14:30:00",
  "model_version": "1.0.0"
}
```

### Test 2: Run Automated Tests

```powershell
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Open coverage report
start htmlcov/index.html
```

---

## 🔧 Troubleshooting

### Issue 1: "Module not found" errors

**Solution:**
```powershell
# Reinstall in editable mode
pip install -e .

# Verify installation
python -c "from src.utils import config; print('OK')"
```

### Issue 2: DuckDB database locked

**Solution:**
```powershell
# Close all connections and delete database
del data\pricing.db

# Re-run ingestion
python -m src.data.ingestion
```

### Issue 3: Port already in use

**Solution:**
```powershell
# Find process using port 8000
netstat -ano | findstr :8000

# Kill process (replace PID)
taskkill /PID <PID> /F

# Or use different port
uvicorn src.api.main:app --port 8001
```

### Issue 4: MLflow not starting

**Solution:**
```powershell
# Start MLflow manually
mlflow ui --host 0.0.0.0 --port 5000

# Or specify backend
mlflow server --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlruns --host 0.0.0.0 --port 5000
```

### Issue 5: Streamlit errors

**Solution:**
```powershell
# Clear Streamlit cache
streamlit cache clear

# Restart with clean state
streamlit run streamlit_app/app.py --server.port 8501
```

---

## 🚀 Production Deployment

### Option 1: Docker Deployment

```powershell
# Build images
docker build -f docker/Dockerfile.api -t pricesurge-x-api:latest .
docker build -f docker/Dockerfile.dashboard -t pricesurge-x-dashboard:latest .

# Run with docker-compose
docker-compose up -d

# View logs
docker-compose logs -f api
docker-compose logs -f dashboard

# Scale API service
docker-compose up -d --scale api=3
```

### Option 2: Cloud Deployment

#### Azure
```powershell
# Login to Azure
az login

# Create resource group
az group create --name pricesurge-rg --location eastus

# Deploy container app
az containerapp create \
  --name pricesurge-api \
  --resource-group pricesurge-rg \
  --image pricesurge-x-api:latest \
  --target-port 8000 \
  --ingress external
```

#### AWS
```powershell
# Push to ECR
aws ecr create-repository --repository-name pricesurge-x
docker tag pricesurge-x-api:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/pricesurge-x:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/pricesurge-x:latest

# Deploy to ECS
aws ecs create-cluster --cluster-name pricesurge-cluster
# ... (configure task definition and service)
```

---

## 📈 Monitoring in Production

### Key Metrics to Track

1. **API Performance**
   - Response time: < 100ms (P95)
   - Throughput: requests/second
   - Error rate: < 1%

2. **Model Performance**
   - Prediction accuracy (RMSE, R²)
   - Feature drift detection
   - Model latency

3. **Business Metrics**
   - Revenue impact
   - Conversion rate changes
   - Customer complaints

4. **Fairness Metrics**
   - Regional price variance
   - Affordability violations
   - Price stability score

### Accessing Monitoring Dashboards

```powershell
# Prometheus metrics
start http://localhost:9090

# Grafana dashboards
start http://localhost:3000
# Login: admin / admin

# MLflow experiments
start http://localhost:5000
```

---

## 🎓 Next Steps

### For Learning
1. **Experiment**: Try different festival scenarios
2. **Tune**: Adjust fairness constraints in config.yaml
3. **Extend**: Add new datasets or features
4. **Optimize**: Improve model performance

### For Production
1. **Security**: Add authentication to API
2. **Scaling**: Deploy on Kubernetes
3. **Monitoring**: Setup alerts in Grafana
4. **CI/CD**: Configure GitHub Actions
5. **Documentation**: Add API versioning

---

## 💡 Tips & Best Practices

### Development
- Use virtual environment for isolation
- Run validation after ingestion
- Check logs in `logs/` directory
- Use MLflow UI to compare experiments

### Production
- Always run in Docker containers
- Use environment variables for secrets
- Enable HTTPS for API endpoints
- Setup automated backups for database
- Monitor fairness metrics daily

### Debugging
- Check logs: `logs/pricesurge_*.log`
- Verify data: Query DuckDB with DBeaver
- Test API: Use Swagger UI at `/docs`
- Inspect features: Check `data/processed/`

---

## 📞 Support

If you encounter issues:
1. Check this guide's troubleshooting section
2. Review logs in `logs/` directory
3. Check GitHub issues
4. Open a new issue with:
   - Error message
   - Steps to reproduce
   - System information
   - Relevant logs

---

## ✅ Success Checklist

Before considering the system production-ready:

- [ ] All 12 datasets ingested successfully
- [ ] Data validation passed (0 critical errors)
- [ ] Feature engineering completed (45+ features)
- [ ] Model trained with R² > 0.90
- [ ] API responding in < 100ms
- [ ] Dashboard loads without errors
- [ ] Fairness checks passing
- [ ] Tests passing (pytest)
- [ ] MLflow tracking configured
- [ ] Monitoring dashboards accessible
- [ ] Documentation reviewed
- [ ] Docker containers running

---

<div align="center">

## 🎉 Congratulations!

You've successfully set up **PriceSurge-X**, a production-grade dynamic pricing system!

**Ready for FAANG-level interviews** ✨

</div>
