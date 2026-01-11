"""
Feature Engineering Pipeline for PriceSurge-X
Creates sophisticated pricing features for Indian market dynamics
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import duckdb
from sklearn.preprocessing import StandardScaler, LabelEncoder

from src.utils import config, logger


class FeatureEngineer:
    """Comprehensive feature engineering for dynamic pricing"""
    
    def __init__(self):
        self.db_path = config.database_path
        self.conn = duckdb.connect(str(self.db_path))
        self.feature_config = config.feature_config
        self.scalers = {}
        self.encoders = {}
    
    def create_demand_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create demand-related features
        - Current demand intensity
        - Demand velocity (rate of change)
        - Trending patterns
        """
        logger.info("Creating demand features...")
        
        # Aggregate sales by product and time
        sales_query = """
        SELECT 
            product_id,
            DATE_TRUNC('day', sale_timestamp) as sale_date,
            COUNT(*) as daily_sales_count,
            SUM(sale_amount) as daily_revenue,
            AVG(sale_amount) as avg_sale_value
        FROM indian_retail_sales
        GROUP BY product_id, DATE_TRUNC('day', sale_timestamp)
        """
        
        sales_df = self.conn.execute(sales_query).df()
        
        # Calculate demand score (normalized)
        sales_df['demand_score'] = (
            sales_df['daily_sales_count'] * 0.6 + 
            (sales_df['daily_revenue'] / sales_df['daily_revenue'].max()) * 100 * 0.4
        )
        
        # Demand velocity (7-day rate of change)
        sales_df = sales_df.sort_values(['product_id', 'sale_date'])
        sales_df['demand_velocity'] = sales_df.groupby('product_id')['demand_score'].pct_change(periods=7)
        
        # Demand trends
        sales_df['demand_trend_7d'] = sales_df.groupby('product_id')['demand_score'].rolling(7).mean().reset_index(0, drop=True)
        sales_df['demand_trend_30d'] = sales_df.groupby('product_id')['demand_score'].rolling(30).mean().reset_index(0, drop=True)
        
        logger.info(f"✓ Created {len(sales_df)} demand feature records")
        return sales_df
    
    def create_temporal_features(self, df: pd.DataFrame, timestamp_col: str) -> pd.DataFrame:
        """
        Create time-based features specific to Indian market
        - Hour of day (peak shopping hours in India: 12-2pm, 8-10pm)
        - Day of week
        - Weekend indicator
        - Month/Season
        """
        logger.info("Creating temporal features...")
        
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        df['hour_of_day'] = df[timestamp_col].dt.hour
        df['day_of_week'] = df[timestamp_col].dt.dayofweek
        df['day_of_month'] = df[timestamp_col].dt.day
        df['week_of_year'] = df[timestamp_col].dt.isocalendar().week
        df['month'] = df[timestamp_col].dt.month
        df['quarter'] = df[timestamp_col].dt.quarter
        df['year'] = df[timestamp_col].dt.year
        
        # Weekend indicator
        df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
        
        # Peak hour indicators (Indian shopping patterns)
        df['is_peak_hour'] = df['hour_of_day'].isin([12, 13, 14, 20, 21, 22]).astype(int)
        df['is_lunch_hour'] = df['hour_of_day'].isin([12, 13, 14]).astype(int)
        df['is_dinner_hour'] = df['hour_of_day'].isin([19, 20, 21, 22]).astype(int)
        df['is_morning'] = df['hour_of_day'].isin([6, 7, 8, 9, 10]).astype(int)
        
        # Season (Indian context)
        def get_indian_season(month):
            if month in [12, 1, 2]:
                return 'Winter'
            elif month in [3, 4, 5]:
                return 'Summer'
            elif month in [6, 7, 8, 9]:
                return 'Monsoon'
            else:
                return 'Post-Monsoon'
        
        df['season'] = df['month'].apply(get_indian_season)
        
        logger.info("✓ Temporal features created")
        return df
    
    def create_festival_features(self, df: pd.DataFrame, date_col: str) -> pd.DataFrame:
        """
        Create festival and event-based features
        Critical for Indian market where festivals drive 40%+ of annual sales
        """
        logger.info("Creating festival features...")
        
        # Indian festivals calendar (2024)
        festivals = {
            'Republic Day': ('2024-01-26', 1, 1.5),
            'Holi': ('2024-03-25', 2, 1.8),
            'Eid': ('2024-04-11', 2, 1.7),
            'Independence Day': ('2024-08-15', 1, 1.5),
            'Raksha Bandhan': ('2024-08-19', 1, 1.6),
            'Ganesh Chaturthi': ('2024-09-07', 10, 2.0),
            'Durga Puja': ('2024-10-10', 5, 2.2),
            'Diwali': ('2024-10-31', 5, 2.5),
            'Christmas': ('2024-12-25', 3, 1.6),
        }
        
        # E-commerce sale events
        sale_events = {
            'Republic Day Sale': ('2024-01-20', 7, 2.0),
            'Big Billion Days': ('2024-10-01', 7, 2.8),
            'Great Indian Festival': ('2024-10-05', 7, 2.8),
            'End of Season Sale': ('2024-06-15', 10, 1.8),
        }
        
        df[date_col] = pd.to_datetime(df[date_col])
        
        df['is_festival_period'] = 0
        df['days_to_festival'] = 999
        df['festival_intensity'] = 1.0
        df['festival_type'] = 'None'
        
        # Check each festival
        for festival_name, (festival_date, duration, intensity) in festivals.items():
            festival_dt = pd.to_datetime(festival_date)
            
            # Mark festival period
            festival_mask = (
                (df[date_col] >= festival_dt - timedelta(days=3)) &
                (df[date_col] <= festival_dt + timedelta(days=duration))
            )
            df.loc[festival_mask, 'is_festival_period'] = 1
            df.loc[festival_mask, 'festival_intensity'] = intensity
            df.loc[festival_mask, 'festival_type'] = festival_name
            
            # Days to festival
            days_diff = (festival_dt - df[date_col]).dt.days
            closer_mask = abs(days_diff) < abs(df['days_to_festival'])
            df.loc[closer_mask, 'days_to_festival'] = days_diff[closer_mask]
        
        # Add sale events
        for event_name, (event_date, duration, intensity) in sale_events.items():
            event_dt = pd.to_datetime(event_date)
            
            event_mask = (
                (df[date_col] >= event_dt) &
                (df[date_col] <= event_dt + timedelta(days=duration))
            )
            df.loc[event_mask, 'is_festival_period'] = 1
            df.loc[event_mask, 'festival_intensity'] = max(df.loc[event_mask, 'festival_intensity'].max(), intensity)
            df.loc[event_mask & (df['festival_type'] == 'None'), 'festival_type'] = event_name
        
        logger.info("✓ Festival features created")
        return df
    
    def create_regional_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create region-specific features for India
        - Regional income levels
        - Price sensitivity
        - Demand intensity by region
        """
        logger.info("Creating regional features...")
        
        # Load regional income data
        income_query = """
        SELECT 
            region,
            AVG(annual_income) as avg_income,
            AVG(price_sensitivity_score) as avg_price_sensitivity,
            COUNT(*) as household_count
        FROM regional_income_spending
        GROUP BY region
        """
        
        regional_income = self.conn.execute(income_query).df()
        
        # Regional demand index from sales
        demand_query = """
        SELECT 
            region,
            COUNT(*) as total_sales,
            AVG(sale_amount) as avg_sale_amount
        FROM indian_retail_sales
        GROUP BY region
        """
        
        regional_demand = self.conn.execute(demand_query).df()
        
        # Merge regional features
        regional_features = pd.merge(regional_income, regional_demand, on='region', how='outer')
        
        # Calculate regional demand index
        max_sales = regional_features['total_sales'].max()
        regional_features['region_demand_index'] = regional_features['total_sales'] / max_sales
        
        # Income tier
        regional_features['regional_income_level'] = pd.qcut(
            regional_features['avg_income'], 
            q=3, 
            labels=['Low', 'Medium', 'High']
        )
        
        # Affordability score (inverse of price sensitivity)
        regional_features['regional_affordability_score'] = 1 - regional_features['avg_price_sensitivity']
        
        # Merge with main dataframe
        if 'region' in df.columns:
            df = pd.merge(df, regional_features, on='region', how='left')
            logger.info("✓ Regional features merged")
        
        return df
    
    def create_inventory_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create inventory-related features
        - Stock levels
        - Inventory pressure (low stock → price increase opportunity)
        - Days of supply
        """
        logger.info("Creating inventory features...")
        
        inventory_query = """
        SELECT 
            product_id,
            AVG(current_stock) as avg_stock_level,
            AVG(current_stock / NULLIF(daily_sales_rate, 0)) as days_of_supply,
            AVG(CASE WHEN current_stock < reorder_point THEN 1 ELSE 0 END) as stockout_risk
        FROM inventory_supply_chain
        GROUP BY product_id
        """
        
        inventory_df = self.conn.execute(inventory_query).df()
        
        # Inventory pressure (0-1 scale, higher = more pressure)
        inventory_df['inventory_pressure'] = np.where(
            inventory_df['days_of_supply'] < 7,
            1.0,
            np.where(
                inventory_df['days_of_supply'] < 14,
                0.5,
                0.1
            )
        )
        
        # Stock status
        inventory_df['stock_status'] = pd.cut(
            inventory_df['avg_stock_level'],
            bins=[0, 50, 200, 500, float('inf')],
            labels=['Critical', 'Low', 'Medium', 'High']
        )
        
        if 'product_id' in df.columns:
            df = pd.merge(df, inventory_df, on='product_id', how='left')
            logger.info("✓ Inventory features merged")
        
        return df
    
    def create_competitor_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create competitive pricing features
        - Competitor average price
        - Price position (percentile)
        - Price gap
        """
        logger.info("Creating competitor features...")
        
        # Amazon prices
        amazon_query = """
        SELECT 
            product_id,
            AVG(current_price) as amazon_avg_price,
            MIN(current_price) as amazon_min_price,
            MAX(current_price) as amazon_max_price
        FROM amazon_india_products
        WHERE availability = 'In Stock'
        GROUP BY product_id
        """
        
        # Flipkart prices
        flipkart_query = """
        SELECT 
            product_id,
            AVG(current_price) as flipkart_avg_price,
            MIN(current_price) as flipkart_min_price,
            MAX(current_price) as flipkart_max_price
        FROM flipkart_products
        WHERE stock_status = 'Available'
        GROUP BY product_id
        """
        
        amazon_prices = self.conn.execute(amazon_query).df()
        flipkart_prices = self.conn.execute(flipkart_query).df()
        
        # Combine competitor prices
        competitor_prices = pd.merge(
            amazon_prices, 
            flipkart_prices, 
            on='product_id', 
            how='outer'
        )
        
        # Overall competitor statistics
        competitor_prices['competitor_price_avg'] = competitor_prices[
            ['amazon_avg_price', 'flipkart_avg_price']
        ].mean(axis=1)
        
        competitor_prices['competitor_price_min'] = competitor_prices[
            ['amazon_min_price', 'flipkart_min_price']
        ].min(axis=1)
        
        competitor_prices['competitor_price_max'] = competitor_prices[
            ['amazon_max_price', 'flipkart_max_price']
        ].max(axis=1)
        
        if 'product_id' in df.columns:
            df = pd.merge(df, competitor_prices, on='product_id', how='left')
            
            # Price position percentile
            if 'current_price' in df.columns:
                df['price_position_percentile'] = (
                    (df['current_price'] - df['competitor_price_min']) / 
                    (df['competitor_price_max'] - df['competitor_price_min'])
                ).clip(0, 1) * 100
                
                df['price_vs_competitor_pct'] = (
                    (df['current_price'] - df['competitor_price_avg']) / 
                    df['competitor_price_avg'] * 100
                )
            
            logger.info("✓ Competitor features merged")
        
        return df
    
    def create_elasticity_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create price elasticity features
        Measures how demand changes with price
        """
        logger.info("Creating elasticity features...")
        
        # Calculate price elasticity from historical data
        elasticity_query = """
        WITH price_demand AS (
            SELECT 
                product_id,
                category,
                sale_amount as price,
                quantity,
                sale_timestamp
            FROM indian_retail_sales
            WHERE quantity > 0 AND sale_amount > 0
        )
        SELECT 
            product_id,
            category,
            CORR(price, quantity) as price_demand_correlation,
            STDDEV(price) / AVG(price) as price_volatility,
            STDDEV(quantity) / AVG(quantity) as demand_volatility
        FROM price_demand
        GROUP BY product_id, category
        HAVING COUNT(*) > 10
        """
        
        elasticity_df = self.conn.execute(elasticity_query).df()
        
        # Estimate price elasticity (simplified)
        elasticity_df['price_elasticity'] = -abs(elasticity_df['price_demand_correlation']) * 1.5
        
        # Category-level elasticity
        category_elasticity = elasticity_df.groupby('category')['price_elasticity'].mean().reset_index()
        category_elasticity.columns = ['category', 'category_price_elasticity']
        
        if 'product_id' in df.columns:
            df = pd.merge(df, elasticity_df[['product_id', 'price_elasticity']], on='product_id', how='left')
        
        if 'category' in df.columns:
            df = pd.merge(df, category_elasticity, on='category', how='left')
            
            # Fill missing with category average
            df['price_elasticity'] = df['price_elasticity'].fillna(df['category_price_elasticity'])
        
        logger.info("✓ Elasticity features created")
        return df
    
    def create_master_feature_table(self) -> pd.DataFrame:
        """
        Create comprehensive master feature table for pricing model
        Combines all feature sets
        """
        logger.info("\n" + "="*80)
        logger.info("CREATING MASTER FEATURE TABLE")
        logger.info("="*80)
        
        # Start with retail sales as base
        base_query = """
        SELECT 
            sale_id,
            product_id,
            category,
            sale_amount as current_price,
            quantity,
            region,
            sale_timestamp,
            is_weekend,
            hour_of_day
        FROM indian_retail_sales
        """
        
        master_df = self.conn.execute(base_query).df()
        logger.info(f"Base dataset: {len(master_df)} records")
        
        # Add temporal features
        master_df = self.create_temporal_features(master_df, 'sale_timestamp')
        
        # Add festival features
        master_df = self.create_festival_features(master_df, 'sale_timestamp')
        
        # Add regional features
        master_df = self.create_regional_features(master_df)
        
        # Add inventory features
        master_df = self.create_inventory_features(master_df)
        
        # Add competitor features
        master_df = self.create_competitor_features(master_df)
        
        # Add elasticity features
        master_df = self.create_elasticity_features(master_df)
        
        # Fill missing values
        master_df = self._handle_missing_values(master_df)
        
        # Save to database
        self.conn.execute("CREATE OR REPLACE TABLE master_features AS SELECT * FROM master_df")
        logger.info(f"\n✓ Master feature table created with {len(master_df)} records and {len(master_df.columns)} features")
        
        # Save to processed directory
        processed_path = config.processed_data_dir / "master_features.parquet"
        master_df.to_parquet(processed_path, index=False)
        logger.info(f"✓ Saved to: {processed_path}")
        
        return master_df
    
    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle missing values strategically"""
        logger.info("Handling missing values...")
        
        # Numeric columns: fill with median
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if df[col].isnull().sum() > 0:
                df[col] = df[col].fillna(df[col].median())
        
        # Categorical columns: fill with mode or 'Unknown'
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        for col in categorical_cols:
            if df[col].isnull().sum() > 0:
                # Convert categorical to object if needed to add new category
                if pd.api.types.is_categorical_dtype(df[col]):
                    df[col] = df[col].astype('object')
                df[col] = df[col].fillna('Unknown')
        
        logger.info("✓ Missing values handled")
        return df
    
    def get_feature_importance_stats(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate feature statistics for analysis"""
        logger.info("Generating feature statistics...")
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        stats = []
        for col in numeric_cols:
            stat = {
                'feature': col,
                'mean': df[col].mean(),
                'std': df[col].std(),
                'min': df[col].min(),
                'max': df[col].max(),
                'missing_pct': (df[col].isnull().sum() / len(df)) * 100,
                'unique_values': df[col].nunique()
            }
            stats.append(stat)
        
        stats_df = pd.DataFrame(stats)
        
        # Save feature statistics
        self.conn.execute("CREATE OR REPLACE TABLE feature_statistics AS SELECT * FROM stats_df")
        logger.info("✓ Feature statistics saved")
        
        return stats_df
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()


class FeatureEngineeringPipeline:
    """Main feature engineering pipeline orchestrator"""
    
    def __init__(self):
        self.engineer = FeatureEngineer()
    
    def run(self):
        """Execute full feature engineering pipeline"""
        try:
            # Create master feature table
            master_df = self.engineer.create_master_feature_table()
            
            # Generate feature statistics
            stats_df = self.engineer.get_feature_importance_stats(master_df)
            
            logger.info("\n" + "="*80)
            logger.info("FEATURE ENGINEERING COMPLETED SUCCESSFULLY")
            logger.info("="*80)
            logger.info(f"\nTotal features created: {len(master_df.columns)}")
            logger.info("\nReady for model training phase")
            
            return master_df
            
        except Exception as e:
            logger.error(f"Feature engineering failed: {str(e)}")
            raise
        finally:
            self.engineer.close()


def main():
    """Main execution function"""
    pipeline = FeatureEngineeringPipeline()
    pipeline.run()


if __name__ == "__main__":
    main()
