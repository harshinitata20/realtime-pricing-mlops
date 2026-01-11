"""
Pipeline Orchestrator for PriceSurge-X
Coordinates data ingestion → validation → feature engineering → training
"""
from typing import Optional
from datetime import datetime

from src.utils import logger
from src.data.ingestion import DataIngestionPipeline
from src.data.validation import DataValidationPipeline
from src.data.feature_engineering import FeatureEngineeringPipeline


class PriceSurgeXPipeline:
    """Main pipeline orchestrator"""
    
    def __init__(self):
        self.start_time = None
        self.end_time = None
        
    def run_full_pipeline(self, skip_ingestion: bool = False):
        """
        Execute complete data pipeline
        
        Args:
            skip_ingestion: Skip data ingestion if data already exists
        """
        self.start_time = datetime.now()
        logger.info("\n" + "="*80)
        logger.info("🚀 PRICESURGE-X FULL PIPELINE EXECUTION")
        logger.info("="*80)
        logger.info(f"Start time: {self.start_time}")
        
        try:
            # Stage 1: Data Ingestion
            if not skip_ingestion:
                logger.info("\n📥 STAGE 1: DATA INGESTION")
                ingestion_pipeline = DataIngestionPipeline()
                ingestion_pipeline.setup_database()
                ingestion_pipeline.ingest_all_datasets()
                ingestion_pipeline.close()
                logger.info("✓ Stage 1 completed")
            else:
                logger.info("\n📥 STAGE 1: SKIPPED (using existing data)")
            
            # Stage 2: Data Validation
            logger.info("\n🔍 STAGE 2: DATA VALIDATION")
            validation_pipeline = DataValidationPipeline()
            validation_success = validation_pipeline.run()
            
            if not validation_success:
                logger.error("❌ Validation failed - stopping pipeline")
                return False
            
            logger.info("✓ Stage 2 completed")
            
            # Stage 3: Feature Engineering
            logger.info("\n⚙️  STAGE 3: FEATURE ENGINEERING")
            feature_pipeline = FeatureEngineeringPipeline()
            feature_pipeline.run()
            logger.info("✓ Stage 3 completed")
            
            # Pipeline completed
            self.end_time = datetime.now()
            duration = (self.end_time - self.start_time).total_seconds()
            
            logger.info("\n" + "="*80)
            logger.info("✅ PIPELINE EXECUTION COMPLETED SUCCESSFULLY")
            logger.info("="*80)
            logger.info(f"End time: {self.end_time}")
            logger.info(f"Total duration: {duration:.2f} seconds ({duration/60:.2f} minutes)")
            logger.info("\n🎯 System ready for model training and deployment")
            
            return True
            
        except Exception as e:
            logger.error(f"\n❌ PIPELINE FAILED: {str(e)}")
            raise


def main():
    """Main execution"""
    pipeline = PriceSurgeXPipeline()
    success = pipeline.run_full_pipeline(skip_ingestion=False)
    
    if not success:
        exit(1)


if __name__ == "__main__":
    main()
