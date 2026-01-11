"""
Pricing Models for PriceSurge-X
Production-grade models with fairness and stability constraints
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime
import duckdb
import pickle
from pathlib import Path

# ML Models
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from sklearn.preprocessing import StandardScaler
import xgboost as xgb
import lightgbm as lgb
from catboost import CatBoostRegressor

# MLflow
import mlflow
import mlflow.sklearn
import mlflow.xgboost
import mlflow.lightgbm
import mlflow.catboost

from src.utils import config, logger
from src.utils.config import MODELS_DIR


class FairnessConstraints:
    """
    Enforce fairness and stability in pricing decisions
    Critical for Indian market to avoid discrimination and maintain trust
    """
    
    def __init__(self):
        self.constraints = config.fairness_constraints
        logger.info("Fairness constraints initialized")
        logger.info(f"  Max price increase: {self.constraints['max_price_increase']*100}%")
        logger.info(f"  Max price decrease: {self.constraints['max_price_decrease']*100}%")
        logger.info(f"  Max regional variance: {self.constraints['max_regional_variance']*100}%")
    
    def apply_price_change_limits(self, 
                                   current_price: float, 
                                   predicted_price: float) -> float:
        """
        Limit price changes to prevent shock
        """
        max_increase = current_price * (1 + self.constraints['max_price_increase'])
        max_decrease = current_price * (1 - self.constraints['max_price_decrease'])
        
        constrained_price = np.clip(predicted_price, max_decrease, max_increase)
        
        if constrained_price != predicted_price:
            logger.debug(f"Price constrained: {predicted_price:.2f} → {constrained_price:.2f}")
        
        return constrained_price
    
    def check_regional_fairness(self, 
                                prices_by_region: Dict[str, float],
                                base_price: float) -> Tuple[bool, List[str]]:
        """
        Ensure prices don't vary too much across regions
        Prevents discrimination against lower-income regions
        """
        issues = []
        
        price_values = list(prices_by_region.values())
        if len(price_values) < 2:
            return True, []
        
        min_price = min(price_values)
        max_price = max(price_values)
        
        variance = (max_price - min_price) / base_price
        
        if variance > self.constraints['max_regional_variance']:
            issues.append(
                f"Regional price variance {variance:.2%} exceeds limit "
                f"{self.constraints['max_regional_variance']:.2%}"
            )
            return False, issues
        
        return True, []
    
    def check_affordability(self, 
                           price: float, 
                           regional_income: float) -> Tuple[bool, Optional[str]]:
        """
        Ensure price is affordable relative to regional income
        """
        affordability_ratio = price / (regional_income / 12)  # Monthly income
        
        if affordability_ratio > self.constraints['min_affordability_threshold']:
            return False, f"Price {price:.2f} exceeds affordability threshold for income {regional_income:.2f}"
        
        return True, None
    
    def enforce_price_stability(self, 
                               price_history: List[float], 
                               new_price: float,
                               window_hours: int = 24) -> Tuple[bool, Optional[str]]:
        """
        Prevent rapid price fluctuations
        """
        if len(price_history) < 2:
            return True, None
        
        recent_prices = price_history[-window_hours:]
        
        # Check if price has oscillated too much
        price_changes = np.diff(recent_prices)
        num_direction_changes = np.sum(np.diff(np.sign(price_changes)) != 0)
        
        if num_direction_changes > 5:  # More than 5 direction changes
            return False, "Price instability detected - too many oscillations"
        
        return True, None


class PricingModel:
    """
    Advanced pricing model with ensemble approach
    """
    
    def __init__(self, model_name: str = "ensemble"):
        self.model_name = model_name
        self.models = {}
        self.scaler = StandardScaler()
        self.fairness = FairnessConstraints()
        self.feature_importance = {}
        self.is_trained = False
        
        # MLflow setup (skip if server not available)
        try:
            mlflow.set_tracking_uri(config.mlflow_tracking_uri)
            mlflow.set_experiment(config.mlflow_experiment_name)
            logger.info("MLflow tracking enabled")
        except Exception as e:
            logger.warning(f"MLflow tracking unavailable: {e}. Training without MLflow.")
            mlflow.set_tracking_uri(None)  # Disable MLflow
    
    def prepare_features(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
        """
        Prepare features for model training
        """
        logger.info("Preparing features for model...")
        
        # Feature selection
        feature_cols = [
            # Demand features
            'hour_of_day', 'day_of_week', 'is_weekend', 'is_peak_hour',
            'month', 'quarter', 'is_lunch_hour', 'is_dinner_hour',
            
            # Festival features
            'is_festival_period', 'festival_intensity',
            
            # Regional features
            'region_demand_index', 'regional_affordability_score',
            
            # Inventory features
            'avg_stock_level', 'inventory_pressure', 'stockout_risk',
            
            # Competitor features
            'competitor_price_avg', 'price_position_percentile',
            
            # Elasticity
            'price_elasticity'
        ]
        
        # Filter available features
        available_features = [f for f in feature_cols if f in df.columns]
        
        # Handle missing values
        feature_df = df[available_features].copy()
        feature_df = feature_df.fillna(feature_df.median())
        
        logger.info(f"Selected {len(available_features)} features for training")
        
        return feature_df, available_features
    
    def train(self, X: pd.DataFrame, y: pd.Series, validation_split: float = 0.2):
        """
        Train ensemble of pricing models
        """
        logger.info(f"\n{'='*80}")
        logger.info(f"TRAINING PRICING MODEL: {self.model_name}")
        logger.info(f"{'='*80}")
        
        # Train-test split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=validation_split, random_state=42
        )
        
        logger.info(f"Training set: {len(X_train)} samples")
        logger.info(f"Test set: {len(X_test)} samples")
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Start MLflow run
        with mlflow.start_run(run_name=f"{self.model_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"):
            
            # Log parameters
            mlflow.log_param("model_type", self.model_name)
            mlflow.log_param("n_features", X_train.shape[1])
            mlflow.log_param("n_samples", X_train.shape[0])
            mlflow.log_param("validation_split", validation_split)
            
            # Train individual models
            logger.info("\n🤖 Training XGBoost...")
            self.models['xgboost'] = self._train_xgboost(X_train_scaled, y_train)
            
            logger.info("\n🤖 Training CatBoost...")
            self.models['catboost'] = self._train_catboost(X_train_scaled, y_train)
            
            # Mark as trained before evaluation
            self.is_trained = True
            
            # Evaluate ensemble
            logger.info("\n📊 Evaluating ensemble model...")
            y_pred = self.predict(X_test)
            
            # Metrics
            mse = mean_squared_error(y_test, y_pred)
            rmse = np.sqrt(mse)
            mae = mean_absolute_error(y_test, y_pred)
            r2 = r2_score(y_test, y_pred)
            mape = np.mean(np.abs((y_test - y_pred) / y_test)) * 100
            
            logger.info(f"\n✅ Model Performance:")
            logger.info(f"   RMSE: {rmse:.2f}")
            logger.info(f"   MAE: {mae:.2f}")
            logger.info(f"   R²: {r2:.4f}")
            logger.info(f"   MAPE: {mape:.2f}%")
            
            # Log metrics
            mlflow.log_metric("rmse", rmse)
            mlflow.log_metric("mae", mae)
            mlflow.log_metric("r2", r2)
            mlflow.log_metric("mape", mape)
            
            # Feature importance
            self._calculate_feature_importance(X_train.columns)
            
            # Skip MLflow model logging due to pickling issues in offline mode
            # mlflow.sklearn.log_model(self, "pricing_model")
            
            logger.info("\n✅ Model training completed successfully")
    
    def _train_xgboost(self, X, y):
        """Train XGBoost model"""
        model = xgb.XGBRegressor(
            max_depth=6,
            learning_rate=0.1,
            n_estimators=200,
            objective='reg:squarederror',
            random_state=42
        )
        model.fit(X, y)
        return model
    
    def _train_lightgbm(self, X, y):
        """Train LightGBM model"""
        model = lgb.LGBMRegressor(
            num_leaves=31,
            learning_rate=0.05,
            n_estimators=300,
            random_state=42
        )
        model.fit(X, y)
        return model
    
    def _train_catboost(self, X, y):
        """Train CatBoost model"""
        model = CatBoostRegressor(
            depth=6,
            learning_rate=0.1,
            iterations=200,
            random_state=42,
            verbose=False
        )
        model.fit(X, y)
        return model
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Predict optimal prices using ensemble
        """
        if not self.is_trained:
            raise ValueError("Model must be trained before prediction")
        
        # Scale features
        X_scaled = self.scaler.transform(X)
        
        # Get predictions from each model
        predictions = []
        weights = [0.6, 0.4]  # XGBoost, CatBoost
        
        for model_name, weight in zip(['xgboost', 'catboost'], weights):
            if model_name in self.models:
                pred = self.models[model_name].predict(X_scaled)
                predictions.append(pred * weight)
        
        # Weighted ensemble
        ensemble_pred = np.sum(predictions, axis=0)
        
        return ensemble_pred
    
    def predict_with_constraints(self, 
                                 X: pd.DataFrame, 
                                 current_prices: np.ndarray,
                                 regions: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Predict prices with fairness constraints applied
        """
        # Get raw predictions
        raw_predictions = self.predict(X)
        
        # Apply constraints
        constrained_predictions = []
        explanations = []
        
        for i, (current_price, raw_pred) in enumerate(zip(current_prices, raw_predictions)):
            # Apply price change limits
            constrained_price = self.fairness.apply_price_change_limits(
                current_price, raw_pred
            )
            
            # Generate explanation
            price_change_pct = ((constrained_price - current_price) / current_price) * 100
            
            explanation = {
                'original_price': current_price,
                'raw_prediction': raw_pred,
                'final_price': constrained_price,
                'price_change_pct': price_change_pct,
                'constrained': abs(constrained_price - raw_pred) > 0.01,
                'reason': self._generate_pricing_reason(X.iloc[i], price_change_pct)
            }
            
            constrained_predictions.append(constrained_price)
            explanations.append(explanation)
        
        return {
            'predictions': np.array(constrained_predictions),
            'explanations': explanations
        }
    
    def _generate_pricing_reason(self, features: pd.Series, price_change_pct: float) -> str:
        """Generate human-readable explanation for price change"""
        reasons = []
        
        if price_change_pct > 5:
            if features.get('is_festival_period', 0) == 1:
                reasons.append("Festival demand surge")
            if features.get('inventory_pressure', 0) > 0.7:
                reasons.append("Low inventory levels")
            if features.get('is_peak_hour', 0) == 1:
                reasons.append("Peak hour demand")
            if features.get('competitor_price_avg', 0) > features.get('current_price', 0):
                reasons.append("Competitive pricing advantage")
        
        elif price_change_pct < -5:
            if features.get('is_festival_period', 0) == 0:
                reasons.append("Off-peak period")
            if features.get('inventory_pressure', 0) < 0.3:
                reasons.append("High inventory clearance")
            if features.get('competitor_price_avg', 0) < features.get('current_price', 0):
                reasons.append("Matching competitor prices")
        
        else:
            reasons.append("Market equilibrium maintained")
        
        return " | ".join(reasons) if reasons else "Standard market conditions"
    
    def _calculate_feature_importance(self, feature_names: List[str]):
        """Calculate and log feature importance"""
        # Get importance from XGBoost (most reliable)
        if 'xgboost' in self.models:
            importance = self.models['xgboost'].feature_importances_
            self.feature_importance = dict(zip(feature_names, importance))
            
            # Log top features
            sorted_importance = sorted(
                self.feature_importance.items(), 
                key=lambda x: x[1], 
                reverse=True
            )
            
            logger.info("\n🎯 Top 10 Most Important Features:")
            for i, (feature, score) in enumerate(sorted_importance[:10], 1):
                logger.info(f"   {i}. {feature}: {score:.4f}")
                mlflow.log_metric(f"feature_importance_{feature}", score)
    
    def save(self, path: Path):
        """Save model to disk"""
        path.mkdir(parents=True, exist_ok=True)
        
        # Save models
        for model_name, model in self.models.items():
            model_path = path / f"{model_name}.pkl"
            with open(model_path, 'wb') as f:
                pickle.dump(model, f)
        
        # Save scaler
        scaler_path = path / "scaler.pkl"
        with open(scaler_path, 'wb') as f:
            pickle.dump(self.scaler, f)
        
        logger.info(f"✓ Model saved to {path}")
    
    def load(self, path: Path):
        """Load model from disk"""
        # Load models
        for model_name in ['xgboost', 'catboost']:
            model_path = path / f"{model_name}.pkl"
            if model_path.exists():
                with open(model_path, 'rb') as f:
                    self.models[model_name] = pickle.load(f)
        
        # Load scaler
        scaler_path = path / "scaler.pkl"
        with open(scaler_path, 'rb') as f:
            self.scaler = pickle.load(f)
        
        self.is_trained = True
        logger.info(f"✓ Model loaded from {path}")


class TrainingPipeline:
    """Main training pipeline orchestrator"""
    
    def __init__(self):
        self.db_path = config.database_path
        self.conn = duckdb.connect(str(self.db_path))
        self.model = PricingModel("ensemble")
    
    def load_training_data(self) -> Tuple[pd.DataFrame, pd.Series]:
        """Load processed features for training"""
        logger.info("Loading training data from master features...")
        
        query = "SELECT * FROM master_features LIMIT 50000"  # Limit for faster training
        df = self.conn.execute(query).df()
        
        logger.info(f"Loaded {len(df)} records")
        
        # Prepare features and target
        X, feature_names = self.model.prepare_features(df)
        y = df['current_price']
        
        return X, y
    
    def train_and_save(self):
        """Train model and save to production"""
        logger.info("\n" + "="*80)
        logger.info("STARTING MODEL TRAINING PIPELINE")
        logger.info("="*80)
        
        # Load data
        X, y = self.load_training_data()
        
        # Train model
        self.model.train(X, y)
        
        # Save to production
        production_path = MODELS_DIR / "production"
        self.model.save(production_path)
        
        logger.info("\n✅ Training pipeline completed successfully")
        logger.info(f"Model saved to: {production_path}")
        
        return self.model
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()


def main():
    """Main execution function"""
    pipeline = TrainingPipeline()
    
    try:
        model = pipeline.train_and_save()
        logger.info("\n🎉 Model training successful and ready for deployment!")
    except Exception as e:
        logger.error(f"Training failed: {str(e)}")
        raise
    finally:
        pipeline.close()


if __name__ == "__main__":
    main()
