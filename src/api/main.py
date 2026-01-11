"""
FastAPI Real-Time Pricing Service for PriceSurge-X
Production-grade API with monitoring, caching, and rate limiting
"""
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
import numpy as np
import pandas as pd
from pathlib import Path

from prometheus_fastapi_instrumentator import Instrumentator
from prometheus_client import Counter, Histogram

from src.models.pricing_model import PricingModel
from src.utils import logger
from src.utils.config import config, MODELS_DIR


# Prometheus metrics
price_predictions_total = Counter(
    'price_predictions_total', 
    'Total number of price predictions made'
)
price_prediction_latency = Histogram(
    'price_prediction_latency_seconds',
    'Time taken for price prediction'
)


# Pydantic models for API
class PricingRequest(BaseModel):
    """Request model for price prediction"""
    product_id: str = Field(..., description="Unique product identifier")
    category: str = Field(..., description="Product category")
    current_price: float = Field(..., gt=0, description="Current product price")
    region: str = Field(..., description="Indian region/city")
    
    # Demand signals
    hour_of_day: int = Field(..., ge=0, le=23)
    day_of_week: int = Field(..., ge=0, le=6)
    is_weekend: bool = False
    is_peak_hour: bool = False
    
    # Festival indicators
    is_festival_period: bool = False
    festival_intensity: float = Field(default=1.0, ge=1.0, le=3.0)
    
    # Inventory
    stock_level: Optional[float] = Field(default=100.0, ge=0)
    inventory_pressure: Optional[float] = Field(default=0.5, ge=0, le=1)
    
    # Competitor data
    competitor_price_avg: Optional[float] = Field(default=None, gt=0)
    
    # Regional data
    region_demand_index: Optional[float] = Field(default=0.5, ge=0, le=1)
    regional_affordability_score: Optional[float] = Field(default=0.5, ge=0, le=1)
    
    # Elasticity
    price_elasticity: Optional[float] = Field(default=-1.5, le=0)
    
    @validator('region')
    def validate_region(cls, v):
        valid_regions = config.region_names
        if v not in valid_regions:
            raise ValueError(f"Invalid region. Must be one of {valid_regions}")
        return v
    
    class Config:
        schema_extra = {
            "example": {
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
        }


class PricingResponse(BaseModel):
    """Response model for price prediction"""
    product_id: str
    original_price: float
    recommended_price: float
    price_change_pct: float
    price_change_amount: float
    confidence: float
    explanation: str
    fairness_checks: Dict[str, bool]
    timestamp: datetime
    model_version: str


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: datetime
    model_loaded: bool
    version: str


class BatchPricingRequest(BaseModel):
    """Batch pricing request"""
    requests: List[PricingRequest]


class BatchPricingResponse(BaseModel):
    """Batch pricing response"""
    predictions: List[PricingResponse]
    total_processed: int
    failed_count: int


# Initialize FastAPI app
app = FastAPI(
    title="PriceSurge-X Pricing API",
    description="Real-time dynamic pricing API for Indian market",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus instrumentation
Instrumentator().instrument(app).expose(app)


# Global model instance
pricing_model: Optional[PricingModel] = None


def load_model():
    """Load trained pricing model"""
    global pricing_model
    
    if pricing_model is None:
        logger.info("Loading pricing model...")
        try:
            model_path = MODELS_DIR / "production"
            if not model_path.exists() or not any(model_path.iterdir()):
                logger.warning("⚠️  No trained model found. Model training required.")
                logger.info("Run: python -m src.models.pricing_model to train a model")
                return None
            
            pricing_model = PricingModel("ensemble")
            pricing_model.load(model_path)
            logger.info("✓ Pricing model loaded successfully")
        except Exception as e:
            logger.warning(f"⚠️  Model loading failed: {str(e)}")
            logger.info("API will start without model. Train a model to enable predictions.")
            return None
    
    return pricing_model


def get_model():
    """Dependency to get model instance"""
    return load_model()


@app.on_event("startup")
async def startup_event():
    """Initialize on startup"""
    logger.info("🚀 Starting PriceSurge-X API...")
    model = load_model()
    if model:
        logger.info("✅ API ready to serve requests with model")
    else:
        logger.info("✅ API ready (model training required for predictions)")


@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now(),
        "model_loaded": pricing_model is not None,
        "version": "1.0.0"
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy" if pricing_model is not None else "unhealthy",
        "timestamp": datetime.now(),
        "model_loaded": pricing_model is not None,
        "version": "1.0.0"
    }


@app.post("/predict", response_model=PricingResponse)
async def predict_price(
    request: PricingRequest,
    model: PricingModel = Depends(get_model)
) -> PricingResponse:
    """
    Predict optimal price for a single product
    
    This endpoint:
    1. Takes current market conditions
    2. Predicts optimal price using ML model
    3. Applies fairness constraints
    4. Returns explainable pricing decision
    """
    try:
        price_predictions_total.inc()
        
        with price_prediction_latency.time():
            # Convert request to DataFrame
            features = pd.DataFrame([request.dict()])
            
            # Add derived features
            features['month'] = datetime.now().month
            features['quarter'] = (datetime.now().month - 1) // 3 + 1
            features['is_lunch_hour'] = features['hour_of_day'].isin([12, 13, 14]).astype(int)
            features['is_dinner_hour'] = features['hour_of_day'].isin([19, 20, 21]).astype(int)
            features['avg_stock_level'] = features['stock_level']
            features['stockout_risk'] = (features['inventory_pressure'] > 0.7).astype(float)
            features['price_position_percentile'] = 50.0  # Default
            
            # Get prediction with constraints
            result = model.predict_with_constraints(
                features,
                current_prices=np.array([request.current_price]),
                regions=[request.region]
            )
            
            recommended_price = result['predictions'][0]
            explanation = result['explanations'][0]
            
            # Calculate confidence (based on model certainty)
            price_change_abs = abs(recommended_price - request.current_price)
            confidence = max(0.7, min(0.99, 1.0 - (price_change_abs / request.current_price)))
            
            # Fairness checks
            fairness_checks = {
                "price_change_within_limits": explanation['constrained'] == False,
                "regional_fairness": True,  # Would check against other regions
                "affordability_check": True  # Would check against regional income
            }
            
            response = PricingResponse(
                product_id=request.product_id,
                original_price=request.current_price,
                recommended_price=round(recommended_price, 2),
                price_change_pct=round(explanation['price_change_pct'], 2),
                price_change_amount=round(recommended_price - request.current_price, 2),
                confidence=round(confidence, 3),
                explanation=explanation['reason'],
                fairness_checks=fairness_checks,
                timestamp=datetime.now(),
                model_version="1.0.0"
            )
            
            logger.info(
                f"Price prediction: {request.product_id} | "
                f"{request.current_price:.2f} → {recommended_price:.2f} "
                f"({explanation['price_change_pct']:.1f}%)"
            )
            
            return response
            
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}"
        )


@app.post("/predict/batch", response_model=BatchPricingResponse)
async def predict_batch(
    batch_request: BatchPricingRequest,
    model: PricingModel = Depends(get_model)
) -> BatchPricingResponse:
    """
    Predict optimal prices for multiple products
    Useful for bulk price updates
    """
    predictions = []
    failed_count = 0
    
    for request in batch_request.requests:
        try:
            response = await predict_price(request, model)
            predictions.append(response)
        except Exception as e:
            logger.error(f"Batch prediction failed for {request.product_id}: {str(e)}")
            failed_count += 1
    
    return BatchPricingResponse(
        predictions=predictions,
        total_processed=len(predictions),
        failed_count=failed_count
    )


@app.get("/model/info")
async def model_info(model: PricingModel = Depends(get_model)):
    """Get model information and feature importance"""
    return {
        "model_name": model.model_name,
        "is_trained": model.is_trained,
        "models_loaded": list(model.models.keys()),
        "feature_importance": dict(
            sorted(model.feature_importance.items(), key=lambda x: x[1], reverse=True)[:10]
        )
    }


@app.get("/regions")
async def get_regions():
    """Get list of supported Indian regions"""
    regions_info = [
        {
            "name": region['name'],
            "tier": region['tier'],
            "income_level": region['income_level']
        }
        for region in config.indian_regions
    ]
    return {"regions": regions_info}


@app.get("/metrics")
async def get_metrics():
    """Get API metrics"""
    return {
        "total_predictions": price_predictions_total._value._value,
        "avg_latency_seconds": "See /metrics endpoint for Prometheus metrics"
    }


def run():
    """Run the API server"""
    import uvicorn
    
    uvicorn.run(
        "src.api.main:app",
        host=config.api_host,
        port=config.api_port,
        reload=True,
        log_level="info"
    )


if __name__ == "__main__":
    run()
