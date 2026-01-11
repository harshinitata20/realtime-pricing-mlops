"""
Data Ingestion Pipeline for PriceSurge-X
Handles ingestion of 10+ Indian market datasets
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
import duckdb
from faker import Faker
from mimesis import Generic
from mimesis.locales import Locale

from src.utils import config, logger


class IndianDataGenerator:
    """Generate synthetic but realistic Indian market data"""
    
    def __init__(self, seed: int = 42):
        self.faker = Faker('en_IN')
        self.generic = Generic(locale=Locale.EN)  # Use EN instead of EN_IN
        np.random.seed(seed)
        Faker.seed(seed)
        
        # Indian cities for regional data
        self.indian_cities = [
            'Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Kolkata',
            'Hyderabad', 'Pune', 'Ahmedabad', 'Jaipur', 'Lucknow'
        ]
        
        # Product categories relevant to India
        self.categories = [
            'Electronics', 'Fashion', 'Groceries', 'Home_Appliances',
            'Books', 'Beauty', 'Sports', 'Toys', 'Furniture', 'Health'
        ]
        
        # Indian festivals
        self.festivals = {
            'Diwali': {'month': 10, 'days': 5, 'impact': 2.5},
            'Holi': {'month': 3, 'days': 2, 'impact': 1.8},
            'Republic_Day': {'month': 1, 'days': 1, 'impact': 1.5},
            'Independence_Day': {'month': 8, 'days': 1, 'impact': 1.5},
            'Raksha_Bandhan': {'month': 8, 'days': 1, 'impact': 1.6},
            'Ganesh_Chaturthi': {'month': 9, 'days': 10, 'impact': 2.0},
            'Onam': {'month': 8, 'days': 10, 'impact': 1.7},
            'Durga_Puja': {'month': 10, 'days': 5, 'impact': 2.2},
        }
    
    def generate_amazon_india_products(self, n_products: int = 5000) -> pd.DataFrame:
        """
        Dataset 1: Amazon India Product Prices
        Purpose: Competitor pricing signal - tracks what Amazon prices products at
        """
        logger.info(f"Generating Amazon India products dataset ({n_products} products)")
        
        products = []
        for _ in range(n_products):
            product = {
                'product_id': f'AMZN_{self.faker.uuid4()[:8]}',
                'product_name': self.generic.food.fruit() + ' ' + self.generic.text.word(),
                'category': np.random.choice(self.categories),
                'brand': self.faker.company(),
                'current_price': np.random.uniform(100, 50000),
                'original_price': np.random.uniform(150, 60000),
                'discount_percent': np.random.uniform(0, 70),
                'rating': np.random.uniform(2.5, 5.0),
                'num_reviews': np.random.randint(0, 10000),
                'availability': np.random.choice(['In Stock', 'Out of Stock', 'Limited'], p=[0.7, 0.1, 0.2]),
                'seller_type': np.random.choice(['Amazon', 'Fulfilled by Amazon', 'Third Party'], p=[0.3, 0.5, 0.2]),
                'prime_eligible': np.random.choice([True, False], p=[0.6, 0.4]),
                'timestamp': datetime.now() - timedelta(days=np.random.randint(0, 30))
            }
            products.append(product)
        
        df = pd.DataFrame(products)
        logger.info(f"✓ Amazon India: {len(df)} products generated")
        return df
    
    def generate_flipkart_products(self, n_products: int = 4500) -> pd.DataFrame:
        """
        Dataset 2: Flipkart Product Prices
        Purpose: Competitive market dynamics - India's largest e-commerce competitor
        """
        logger.info(f"Generating Flipkart products dataset ({n_products} products)")
        
        products = []
        for _ in range(n_products):
            product = {
                'product_id': f'FK_{self.faker.uuid4()[:8]}',
                'product_name': self.generic.food.vegetable() + ' ' + self.generic.text.word(),
                'category': np.random.choice(self.categories),
                'brand': self.faker.company(),
                'current_price': np.random.uniform(120, 48000),
                'mrp': np.random.uniform(150, 60000),
                'flipkart_assured': np.random.choice([True, False], p=[0.55, 0.45]),
                'rating': np.random.uniform(2.8, 4.9),
                'num_ratings': np.random.randint(0, 8000),
                'stock_status': np.random.choice(['Available', 'Out of Stock', 'Few Left'], p=[0.65, 0.15, 0.2]),
                'delivery_time_days': np.random.choice([1, 2, 3, 5, 7], p=[0.2, 0.3, 0.25, 0.15, 0.1]),
                'timestamp': datetime.now() - timedelta(days=np.random.randint(0, 30))
            }
            products.append(product)
        
        df = pd.DataFrame(products)
        logger.info(f"✓ Flipkart: {len(df)} products generated")
        return df
    
    def generate_bigbasket_grocery(self, n_products: int = 3000) -> pd.DataFrame:
        """
        Dataset 3: BigBasket Grocery Sales
        Purpose: Daily essentials demand - high-frequency purchase patterns
        """
        logger.info(f"Generating BigBasket grocery dataset ({n_products} records)")
        
        grocery_items = [
            'Rice', 'Wheat Flour', 'Dal', 'Milk', 'Eggs', 'Bread', 'Vegetables',
            'Fruits', 'Cooking Oil', 'Sugar', 'Salt', 'Spices', 'Tea', 'Coffee'
        ]
        
        records = []
        for _ in range(n_products):
            hour = np.random.choice([7, 8, 9, 10, 17, 18, 19, 20, 21], 
                                   p=[0.08, 0.12, 0.15, 0.1, 0.12, 0.15, 0.15, 0.08, 0.05])
            
            record = {
                'order_id': f'BB_{self.faker.uuid4()[:8]}',
                'product_name': np.random.choice(grocery_items),
                'category': 'Groceries',
                'quantity': np.random.randint(1, 10),
                'unit_price': np.random.uniform(20, 500),
                'total_price': 0,  # Will calculate
                'order_timestamp': datetime.now() - timedelta(
                    days=int(np.random.randint(0, 90)),
                    hours=int(hour),
                    minutes=int(np.random.randint(0, 60))
                ),
                'region': np.random.choice(self.indian_cities),
                'delivery_slot': np.random.choice(['Morning', 'Afternoon', 'Evening']),
                'is_express': np.random.choice([True, False], p=[0.3, 0.7])
            }
            record['total_price'] = record['quantity'] * record['unit_price']
            records.append(record)
        
        df = pd.DataFrame(records)
        logger.info(f"✓ BigBasket: {len(df)} grocery orders generated")
        return df
    
    def generate_indian_retail_sales(self, n_records: int = 10000) -> pd.DataFrame:
        """
        Dataset 4: Indian Retail Sales
        Purpose: Core demand & seasonality patterns across India
        """
        logger.info(f"Generating Indian retail sales dataset ({n_records} records)")
        
        records = []
        start_date = datetime.now() - timedelta(days=365)
        
        for _ in range(n_records):
            date = start_date + timedelta(days=np.random.randint(0, 365))
            
            # Festival boost
            festival_multiplier = 1.0
            for festival, info in self.festivals.items():
                if date.month == info['month']:
                    festival_multiplier = info['impact']
                    break
            
            record = {
                'sale_id': f'RS_{self.faker.uuid4()[:8]}',
                'product_id': f'PROD_{np.random.randint(1000, 9999)}',
                'category': np.random.choice(self.categories),
                'sale_amount': np.random.uniform(200, 10000) * festival_multiplier,
                'quantity': np.random.randint(1, 5),
                'region': np.random.choice(self.indian_cities),
                'store_type': np.random.choice(['Mall', 'Standalone', 'Department Store']),
                'payment_method': np.random.choice(['Card', 'UPI', 'Cash', 'Wallet'], 
                                                   p=[0.3, 0.45, 0.15, 0.1]),
                'customer_age_group': np.random.choice(['18-25', '26-35', '36-45', '46-60', '60+']),
                'sale_timestamp': date,
                'is_weekend': date.weekday() >= 5,
                'hour_of_day': np.random.randint(10, 22)
            }
            records.append(record)
        
        df = pd.DataFrame(records)
        logger.info(f"✓ Retail Sales: {len(df)} transactions generated")
        return df
    
    def generate_netflix_india_engagement(self, n_records: int = 8000) -> pd.DataFrame:
        """
        Dataset 5: Netflix India User Engagement
        Purpose: Engagement-based demand intensity (viewing hours → subscription willingness)
        """
        logger.info(f"Generating Netflix India engagement dataset ({n_records} records)")
        
        records = []
        for _ in range(n_records):
            record = {
                'user_id': f'NF_{self.faker.uuid4()[:8]}',
                'region': np.random.choice(self.indian_cities),
                'viewing_hours_daily': np.random.exponential(2.5),
                'content_type': np.random.choice(['Movies', 'Series', 'Documentaries'], 
                                                 p=[0.4, 0.5, 0.1]),
                'subscription_plan': np.random.choice(['Mobile', 'Basic', 'Standard', 'Premium'],
                                                      p=[0.35, 0.30, 0.25, 0.10]),
                'engagement_score': np.random.uniform(0, 100),
                'churned': np.random.choice([True, False], p=[0.15, 0.85]),
                'account_age_days': np.random.randint(1, 1000),
                'device_type': np.random.choice(['Mobile', 'TV', 'Laptop', 'Tablet']),
                'timestamp': datetime.now() - timedelta(days=np.random.randint(0, 30))
            }
            records.append(record)
        
        df = pd.DataFrame(records)
        logger.info(f"✓ Netflix India: {len(df)} user records generated")
        return df
    
    def generate_zomato_restaurant_demand(self, n_records: int = 12000) -> pd.DataFrame:
        """
        Dataset 6: Zomato Restaurant Demand
        Purpose: Surge-like demand behavior (lunch/dinner spikes)
        """
        logger.info(f"Generating Zomato demand dataset ({n_records} records)")
        
        records = []
        for _ in range(n_records):
            hour = np.random.choice([12, 13, 14, 19, 20, 21, 22], 
                                   p=[0.15, 0.20, 0.15, 0.15, 0.20, 0.10, 0.05])
            
            # Surge pricing during peak hours
            is_peak = hour in [13, 14, 20, 21]
            surge_multiplier = np.random.uniform(1.2, 1.8) if is_peak else 1.0
            
            record = {
                'order_id': f'ZM_{self.faker.uuid4()[:8]}',
                'restaurant_id': f'REST_{np.random.randint(1000, 5000)}',
                'order_value': np.random.uniform(200, 2000) * surge_multiplier,
                'delivery_fee': np.random.uniform(20, 80) * surge_multiplier,
                'surge_multiplier': surge_multiplier,
                'region': np.random.choice(self.indian_cities),
                'order_timestamp': datetime.now() - timedelta(
                    days=int(np.random.randint(0, 60)),
                    hours=int(hour),
                    minutes=int(np.random.randint(0, 60))
                ),
                'cuisine_type': np.random.choice(['North Indian', 'South Indian', 'Chinese', 
                                                 'Fast Food', 'Continental']),
                'delivery_time_mins': np.random.randint(20, 60),
                'is_weekend': np.random.choice([True, False], p=[0.3, 0.7]),
                'weather_condition': np.random.choice(['Clear', 'Rainy', 'Hot'], p=[0.6, 0.25, 0.15])
            }
            records.append(record)
        
        df = pd.DataFrame(records)
        logger.info(f"✓ Zomato: {len(df)} orders generated")
        return df
    
    def generate_swiggy_orders(self, n_records: int = 11000) -> pd.DataFrame:
        """
        Dataset 7: Swiggy Order Demand
        Purpose: Time-based spikes (lunch/dinner rush)
        """
        logger.info(f"Generating Swiggy orders dataset ({n_records} records)")
        
        records = []
        for _ in range(n_records):
            hour = np.random.choice([11, 12, 13, 14, 18, 19, 20, 21, 22], 
                                   p=[0.08, 0.15, 0.17, 0.12, 0.10, 0.15, 0.15, 0.06, 0.02])
            
            record = {
                'order_id': f'SW_{self.faker.uuid4()[:8]}',
                'order_value': np.random.uniform(150, 1500),
                'discount_applied': np.random.uniform(0, 200),
                'delivery_charge': np.random.uniform(15, 70),
                'region': np.random.choice(self.indian_cities),
                'order_time': datetime.now() - timedelta(
                    days=int(np.random.randint(0, 60)),
                    hours=int(hour),
                    minutes=int(np.random.randint(0, 60))
                ),
                'prep_time_mins': np.random.randint(10, 40),
                'delivery_time_mins': np.random.randint(15, 50),
                'payment_method': np.random.choice(['UPI', 'Card', 'Cash', 'Wallet'], 
                                                   p=[0.50, 0.25, 0.15, 0.10]),
                'is_peak_hour': hour in [13, 14, 20, 21],
                'customer_rating': np.random.uniform(3.0, 5.0)
            }
            records.append(record)
        
        df = pd.DataFrame(records)
        logger.info(f"✓ Swiggy: {len(df)} orders generated")
        return df
    
    def generate_ecommerce_clickstream(self, n_events: int = 50000) -> pd.DataFrame:
        """
        Dataset 8: Indian E-Commerce Clickstream
        Purpose: User intent & price sensitivity (browsing → cart → purchase funnel)
        """
        logger.info(f"Generating e-commerce clickstream dataset ({n_events} events)")
        
        events = []
        event_types = ['view', 'cart', 'purchase', 'remove_from_cart']
        
        for _ in range(n_events):
            event = {
                'session_id': f'SES_{self.faker.uuid4()[:8]}',
                'user_id': f'USER_{np.random.randint(10000, 99999)}',
                'product_id': f'PROD_{np.random.randint(1000, 9999)}',
                'event_type': np.random.choice(event_types, p=[0.60, 0.25, 0.10, 0.05]),
                'product_price': np.random.uniform(100, 20000),
                'timestamp': datetime.now() - timedelta(
                    days=int(np.random.randint(0, 30)),
                    hours=int(np.random.randint(0, 24)),
                    minutes=int(np.random.randint(0, 60))
                ),
                'time_on_page_seconds': np.random.randint(5, 300),
                'region': np.random.choice(self.indian_cities),
                'device': np.random.choice(['Mobile', 'Desktop', 'Tablet'], p=[0.65, 0.30, 0.05]),
                'source': np.random.choice(['Organic', 'Paid', 'Social', 'Direct'], 
                                          p=[0.40, 0.25, 0.20, 0.15])
            }
            events.append(event)
        
        df = pd.DataFrame(events)
        logger.info(f"✓ Clickstream: {len(df)} events generated")
        return df
    
    def generate_inventory_supply_chain(self, n_records: int = 3000) -> pd.DataFrame:
        """
        Dataset 9: Inventory & Supply Chain
        Purpose: Stock-aware pricing (low inventory → price increase)
        """
        logger.info(f"Generating inventory dataset ({n_records} records)")
        
        records = []
        for _ in range(n_records):
            stock_level = np.random.randint(0, 1000)
            
            record = {
                'product_id': f'PROD_{np.random.randint(1000, 9999)}',
                'warehouse_id': f'WH_{np.random.choice(["MUM", "DEL", "BLR", "CHN", "HYD"])}',
                'current_stock': stock_level,
                'reorder_point': np.random.randint(50, 200),
                'max_stock': np.random.randint(500, 2000),
                'daily_sales_rate': np.random.uniform(5, 50),
                'lead_time_days': np.random.randint(3, 15),
                'stockout_cost': np.random.uniform(500, 5000),
                'holding_cost_per_unit': np.random.uniform(1, 20),
                'region': np.random.choice(self.indian_cities),
                'supplier_reliability': np.random.uniform(0.7, 1.0),
                'last_restock_date': datetime.now() - timedelta(days=np.random.randint(1, 30)),
                'timestamp': datetime.now()
            }
            records.append(record)
        
        df = pd.DataFrame(records)
        logger.info(f"✓ Inventory: {len(df)} SKUs generated")
        return df
    
    def generate_festival_sales(self, n_records: int = 8000) -> pd.DataFrame:
        """
        Dataset 10: Festival-Aware Sales (India)
        Purpose: Event-driven demand (Diwali, Big Billion Days, Great Indian Festival)
        """
        logger.info(f"Generating festival sales dataset ({n_records} records)")
        
        records = []
        for _ in range(n_records):
            # Pick a random festival
            festival_name = np.random.choice(list(self.festivals.keys()))
            festival_info = self.festivals[festival_name]
            
            # Generate date around festival period
            base_date = datetime(2024, festival_info['month'], 15)
            date_offset = np.random.randint(-5, festival_info['days'] + 5)
            sale_date = base_date + timedelta(days=date_offset)
            
            # Sales boost during festival
            is_festival_day = 0 <= date_offset < festival_info['days']
            multiplier = festival_info['impact'] if is_festival_day else 1.0
            
            record = {
                'sale_id': f'FEST_{self.faker.uuid4()[:8]}',
                'product_id': f'PROD_{np.random.randint(1000, 9999)}',
                'category': np.random.choice(self.categories),
                'sale_amount': np.random.uniform(500, 30000) * multiplier,
                'discount_percent': np.random.uniform(10, 70) if is_festival_day else np.random.uniform(0, 20),
                'festival_name': festival_name,
                'is_festival_day': is_festival_day,
                'festival_impact_multiplier': multiplier,
                'sale_date': sale_date,
                'region': np.random.choice(self.indian_cities),
                'customer_segment': np.random.choice(['Premium', 'Mid-tier', 'Budget'], 
                                                     p=[0.15, 0.50, 0.35])
            }
            records.append(record)
        
        df = pd.DataFrame(records)
        logger.info(f"✓ Festival Sales: {len(df)} transactions generated")
        return df
    
    def generate_regional_income_spending(self, n_records: int = 2000) -> pd.DataFrame:
        """
        Dataset 11: Regional Income & Spending Patterns
        Purpose: Fairness & affordability constraints
        """
        logger.info(f"Generating regional income dataset ({n_records} records)")
        
        # Income levels by city tier
        income_ranges = {
            'Mumbai': (400000, 1200000),
            'Delhi': (380000, 1100000),
            'Bangalore': (420000, 1300000),
            'Chennai': (350000, 900000),
            'Kolkata': (320000, 850000),
            'Hyderabad': (380000, 1000000),
            'Pune': (360000, 950000),
            'Ahmedabad': (340000, 900000),
            'Jaipur': (300000, 800000),
            'Lucknow': (280000, 750000)
        }
        
        records = []
        for _ in range(n_records):
            region = np.random.choice(self.indian_cities)
            income_range = income_ranges.get(region, (300000, 900000))
            annual_income = np.random.uniform(*income_range)
            
            record = {
                'region': region,
                'household_id': f'HH_{self.faker.uuid4()[:8]}',
                'annual_income': annual_income,
                'monthly_income': annual_income / 12,
                'household_size': np.random.randint(2, 6),
                'monthly_spending': annual_income / 12 * np.random.uniform(0.6, 0.9),
                'spending_on_retail': annual_income / 12 * np.random.uniform(0.15, 0.35),
                'price_sensitivity_score': np.random.uniform(0, 1),
                'income_tier': 'High' if annual_income > 800000 else 'Medium' if annual_income > 500000 else 'Low',
                'occupation': np.random.choice(['IT', 'Business', 'Service', 'Government', 'Other']),
                'timestamp': datetime.now()
            }
            records.append(record)
        
        df = pd.DataFrame(records)
        logger.info(f"✓ Regional Income: {len(df)} households generated")
        return df
    
    def generate_realtime_sales_stream(self, n_records: int = 5000) -> pd.DataFrame:
        """
        Dataset 12: Real-time Sales Stream (Simulation)
        Purpose: Stress testing & rollback simulation
        """
        logger.info(f"Generating real-time sales stream ({n_records} records)")
        
        records = []
        current_time = datetime.now()
        
        for i in range(n_records):
            # Simulate continuous stream with second-level granularity
            timestamp = current_time - timedelta(seconds=n_records - i)
            
            record = {
                'event_id': f'RT_{i:06d}',
                'product_id': f'PROD_{np.random.randint(1000, 9999)}',
                'region': np.random.choice(self.indian_cities),
                'sale_amount': np.random.uniform(100, 5000),
                'quantity': np.random.randint(1, 5),
                'customer_segment': np.random.choice(['New', 'Returning', 'VIP'], 
                                                     p=[0.3, 0.6, 0.1]),
                'timestamp': timestamp,
                'event_type': np.random.choice(['sale', 'return', 'view'], p=[0.70, 0.05, 0.25]),
                'conversion_rate': np.random.uniform(0.01, 0.15),
                'price_at_sale': np.random.uniform(100, 5000),
                'competitor_price_avg': np.random.uniform(100, 5000)
            }
            records.append(record)
        
        df = pd.DataFrame(records)
        logger.info(f"✓ Real-time Stream: {len(df)} events generated")
        return df


class DataIngestionPipeline:
    """Main data ingestion pipeline orchestrator"""
    
    def __init__(self):
        self.generator = IndianDataGenerator()
        self.raw_dir = config.raw_data_dir
        self.db_path = config.database_path
        self.conn = None
    
    def setup_database(self):
        """Initialize DuckDB database"""
        logger.info(f"Setting up DuckDB at {self.db_path}")
        self.conn = duckdb.connect(str(self.db_path))
        logger.info("✓ DuckDB connection established")
    
    def ingest_all_datasets(self):
        """Ingest all 12 Indian market datasets"""
        logger.info("="*80)
        logger.info("STARTING DATA INGESTION PIPELINE - PriceSurge-X")
        logger.info("="*80)
        
        datasets = {
            'amazon_india_products': self.generator.generate_amazon_india_products,
            'flipkart_products': self.generator.generate_flipkart_products,
            'bigbasket_grocery': self.generator.generate_bigbasket_grocery,
            'indian_retail_sales': self.generator.generate_indian_retail_sales,
            'netflix_india_engagement': self.generator.generate_netflix_india_engagement,
            'zomato_restaurant_demand': self.generator.generate_zomato_restaurant_demand,
            'swiggy_orders': self.generator.generate_swiggy_orders,
            'ecommerce_clickstream': self.generator.generate_ecommerce_clickstream,
            'inventory_supply_chain': self.generator.generate_inventory_supply_chain,
            'festival_sales': self.generator.generate_festival_sales,
            'regional_income_spending': self.generator.generate_regional_income_spending,
            'realtime_sales_stream': self.generator.generate_realtime_sales_stream
        }
        
        for dataset_name, generator_func in datasets.items():
            try:
                logger.info(f"\n📊 Processing: {dataset_name}")
                
                # Generate data
                df = generator_func()
                
                # Save to CSV (raw)
                csv_path = self.raw_dir / f"{dataset_name}.csv"
                df.to_csv(csv_path, index=False)
                logger.info(f"   Saved to: {csv_path}")
                
                # Load into DuckDB
                self.conn.execute(f"CREATE OR REPLACE TABLE {dataset_name} AS SELECT * FROM df")
                logger.info(f"   Loaded to DuckDB table: {dataset_name}")
                
                # Show stats
                count = self.conn.execute(f"SELECT COUNT(*) FROM {dataset_name}").fetchone()[0]
                logger.info(f"   ✓ Total records: {count:,}")
                
            except Exception as e:
                logger.error(f"   ✗ Error processing {dataset_name}: {str(e)}")
                raise
        
        logger.info("\n" + "="*80)
        logger.info("DATA INGESTION COMPLETED SUCCESSFULLY")
        logger.info("="*80)
        self._print_summary()
    
    def _print_summary(self):
        """Print ingestion summary"""
        logger.info("\n📈 INGESTION SUMMARY:")
        
        tables = self.conn.execute("SHOW TABLES").fetchall()
        logger.info(f"\nTotal tables created: {len(tables)}")
        
        for table in tables:
            table_name = table[0]
            count = self.conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
            logger.info(f"   • {table_name}: {count:,} records")
        
        logger.info(f"\n💾 Database location: {self.db_path}")
        logger.info(f"📁 Raw CSV files: {self.raw_dir}")
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")


def main():
    """Main execution function"""
    pipeline = DataIngestionPipeline()
    
    try:
        pipeline.setup_database()
        pipeline.ingest_all_datasets()
    except Exception as e:
        logger.error(f"Pipeline failed: {str(e)}")
        raise
    finally:
        pipeline.close()


if __name__ == "__main__":
    main()
