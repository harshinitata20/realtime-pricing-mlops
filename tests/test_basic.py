"""
Basic test suite for PriceSurge-X
"""
import pytest
import pandas as pd
import numpy as np
from datetime import datetime

from src.data.ingestion import IndianDataGenerator
from src.models.pricing_model import PricingModel, FairnessConstraints


class TestDataGeneration:
    """Test data generation functionality"""
    
    def test_amazon_data_generation(self):
        """Test Amazon India product data generation"""
        generator = IndianDataGenerator()
        df = generator.generate_amazon_india_products(n_products=100)
        
        assert len(df) == 100
        assert 'product_id' in df.columns
        assert 'current_price' in df.columns
        assert df['current_price'].min() > 0
    
    def test_regional_data_contains_valid_cities(self):
        """Test that generated data uses valid Indian cities"""
        generator = IndianDataGenerator()
        df = generator.generate_indian_retail_sales(n_records=100)
        
        valid_cities = generator.indian_cities
        assert all(df['region'].isin(valid_cities))


class TestFairnessConstraints:
    """Test fairness constraint enforcement"""
    
    def test_price_change_limits(self):
        """Test price increase/decrease limits"""
        fairness = FairnessConstraints()
        
        current_price = 1000.0
        
        # Test increase limit
        high_prediction = 2000.0  # 100% increase
        constrained = fairness.apply_price_change_limits(current_price, high_prediction)
        assert constrained <= current_price * 1.15  # Max 15% increase
        
        # Test decrease limit
        low_prediction = 500.0  # 50% decrease
        constrained = fairness.apply_price_change_limits(current_price, low_prediction)
        assert constrained >= current_price * 0.80  # Max 20% decrease
    
    def test_regional_fairness_check(self):
        """Test regional price fairness"""
        fairness = FairnessConstraints()
        
        # Acceptable variance
        prices = {'Mumbai': 1000, 'Delhi': 1100, 'Bangalore': 1050}
        passed, issues = fairness.check_regional_fairness(prices, base_price=1000)
        assert passed is True
        
        # Excessive variance
        prices_unfair = {'Mumbai': 1000, 'Tier2_City': 1500}
        passed, issues = fairness.check_regional_fairness(prices_unfair, base_price=1000)
        assert passed is False


class TestPricingModel:
    """Test pricing model functionality"""
    
    def test_model_initialization(self):
        """Test model can be initialized"""
        model = PricingModel("test_model")
        assert model.model_name == "test_model"
        assert model.is_trained is False
    
    def test_feature_preparation(self):
        """Test feature preparation"""
        model = PricingModel("test")
        
        # Create sample data
        data = {
            'hour_of_day': [14, 20],
            'day_of_week': [2, 5],
            'is_weekend': [False, True],
            'is_peak_hour': [True, True],
            'current_price': [1000, 1500]
        }
        df = pd.DataFrame(data)
        
        X, feature_names = model.prepare_features(df)
        assert len(feature_names) > 0
        assert X.shape[0] == 2


class TestAPI:
    """Test API endpoints"""
    
    # These would require FastAPI TestClient
    pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
