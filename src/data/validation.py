"""
Data Validation Pipeline for PriceSurge-X
Ensures data quality, completeness, and business rule compliance
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Any
import duckdb
from dataclasses import dataclass

from src.utils import config, logger


@dataclass
class ValidationResult:
    """Validation result container"""
    dataset_name: str
    passed: bool
    total_checks: int
    failed_checks: int
    errors: List[str]
    warnings: List[str]
    timestamp: datetime
    
    def to_dict(self) -> Dict:
        return {
            'dataset_name': self.dataset_name,
            'passed': self.passed,
            'total_checks': self.total_checks,
            'failed_checks': self.failed_checks,
            'errors': self.errors,
            'warnings': self.warnings,
            'timestamp': self.timestamp
        }


class DataQualityValidator:
    """Comprehensive data quality validation"""
    
    def __init__(self):
        self.db_path = config.database_path
        self.conn = duckdb.connect(str(self.db_path))
        self.validation_results = []
    
    def validate_dataset(self, dataset_name: str) -> ValidationResult:
        """Main validation orchestrator for a dataset"""
        logger.info(f"\n🔍 Validating: {dataset_name}")
        
        errors = []
        warnings = []
        total_checks = 0
        failed_checks = 0
        
        try:
            # Load dataset
            df = self.conn.execute(f"SELECT * FROM {dataset_name}").df()
            
            # Run validation checks
            checks = [
                self._check_null_values,
                self._check_duplicates,
                self._check_data_types,
                self._check_value_ranges,
                self._check_business_rules,
                self._check_completeness,
                self._check_consistency
            ]
            
            for check_func in checks:
                total_checks += 1
                check_errors, check_warnings = check_func(df, dataset_name)
                
                if check_errors:
                    failed_checks += 1
                    errors.extend(check_errors)
                
                warnings.extend(check_warnings)
            
            passed = failed_checks == 0
            
            result = ValidationResult(
                dataset_name=dataset_name,
                passed=passed,
                total_checks=total_checks,
                failed_checks=failed_checks,
                errors=errors,
                warnings=warnings,
                timestamp=datetime.now()
            )
            
            self._log_validation_result(result)
            return result
            
        except Exception as e:
            logger.error(f"Validation failed for {dataset_name}: {str(e)}")
            return ValidationResult(
                dataset_name=dataset_name,
                passed=False,
                total_checks=total_checks,
                failed_checks=total_checks,
                errors=[f"Critical error: {str(e)}"],
                warnings=[],
                timestamp=datetime.now()
            )
    
    def _check_null_values(self, df: pd.DataFrame, dataset_name: str) -> Tuple[List[str], List[str]]:
        """Check for unexpected null values"""
        errors = []
        warnings = []
        
        null_counts = df.isnull().sum()
        null_cols = null_counts[null_counts > 0]
        
        if len(null_cols) > 0:
            for col, count in null_cols.items():
                null_pct = (count / len(df)) * 100
                
                # Critical columns should have no nulls
                critical_columns = ['product_id', 'timestamp', 'region', 'price', 
                                   'order_id', 'sale_id', 'event_id']
                
                if any(crit in col.lower() for crit in critical_columns):
                    if null_pct > 0:
                        errors.append(f"Critical column '{col}' has {null_pct:.2f}% null values")
                elif null_pct > 10:
                    warnings.append(f"Column '{col}' has {null_pct:.2f}% null values")
        
        return errors, warnings
    
    def _check_duplicates(self, df: pd.DataFrame, dataset_name: str) -> Tuple[List[str], List[str]]:
        """Check for duplicate records"""
        errors = []
        warnings = []
        
        # Check for ID column duplicates
        id_columns = [col for col in df.columns if 'id' in col.lower()]
        
        for id_col in id_columns:
            if id_col in df.columns:
                dup_count = df[id_col].duplicated().sum()
                if dup_count > 0:
                    dup_pct = (dup_count / len(df)) * 100
                    if dup_pct > 5:
                        errors.append(f"Column '{id_col}' has {dup_count} duplicates ({dup_pct:.2f}%)")
                    else:
                        warnings.append(f"Column '{id_col}' has {dup_count} duplicates ({dup_pct:.2f}%)")
        
        return errors, warnings
    
    def _check_data_types(self, df: pd.DataFrame, dataset_name: str) -> Tuple[List[str], List[str]]:
        """Validate data types"""
        errors = []
        warnings = []
        
        # Check price columns are numeric
        price_cols = [col for col in df.columns if 'price' in col.lower() or 'amount' in col.lower()]
        for col in price_cols:
            if col in df.columns and not pd.api.types.is_numeric_dtype(df[col]):
                errors.append(f"Price column '{col}' is not numeric type")
        
        # Check timestamp columns
        timestamp_cols = [col for col in df.columns if 'time' in col.lower() or 'date' in col.lower()]
        for col in timestamp_cols:
            if col in df.columns:
                try:
                    pd.to_datetime(df[col])
                except:
                    errors.append(f"Timestamp column '{col}' cannot be converted to datetime")
        
        return errors, warnings
    
    def _check_value_ranges(self, df: pd.DataFrame, dataset_name: str) -> Tuple[List[str], List[str]]:
        """Check if values are within acceptable ranges"""
        errors = []
        warnings = []
        
        # Price checks
        price_cols = [col for col in df.columns if 'price' in col.lower() or 'amount' in col.lower()]
        for col in price_cols:
            if col in df.columns:
                # Negative prices
                if (df[col] < 0).any():
                    errors.append(f"Column '{col}' contains negative values")
                
                # Extremely high prices (outliers)
                if (df[col] > 1000000).any():
                    warnings.append(f"Column '{col}' contains values > 1M (potential outliers)")
        
        # Rating checks
        rating_cols = [col for col in df.columns if 'rating' in col.lower()]
        for col in rating_cols:
            if col in df.columns:
                if (df[col] < 0).any() or (df[col] > 5).any():
                    errors.append(f"Rating column '{col}' has values outside [0, 5] range")
        
        # Percentage checks
        pct_cols = [col for col in df.columns if 'percent' in col.lower() or 'pct' in col.lower()]
        for col in pct_cols:
            if col in df.columns:
                if (df[col] < 0).any() or (df[col] > 100).any():
                    warnings.append(f"Percentage column '{col}' has values outside [0, 100] range")
        
        return errors, warnings
    
    def _check_business_rules(self, df: pd.DataFrame, dataset_name: str) -> Tuple[List[str], List[str]]:
        """Validate business logic rules"""
        errors = []
        warnings = []
        
        # Rule: Current price should be <= Original price
        if 'current_price' in df.columns and 'original_price' in df.columns:
            violations = (df['current_price'] > df['original_price']).sum()
            if violations > 0:
                warnings.append(f"{violations} records have current_price > original_price")
        
        # Rule: Discount should match price difference
        if 'discount_percent' in df.columns and 'current_price' in df.columns and 'original_price' in df.columns:
            expected_discount = ((df['original_price'] - df['current_price']) / df['original_price'] * 100).fillna(0)
            actual_discount = df['discount_percent']
            diff = abs(expected_discount - actual_discount)
            
            if (diff > 5).sum() > len(df) * 0.1:  # More than 10% mismatch
                warnings.append(f"Discount percentage mismatch in {(diff > 5).sum()} records")
        
        # Rule: Stock levels should be non-negative
        if 'current_stock' in df.columns:
            if (df['current_stock'] < 0).any():
                errors.append(f"Negative stock levels found")
        
        # Rule: Delivery time should be reasonable
        if 'delivery_time_mins' in df.columns:
            if (df['delivery_time_mins'] > 180).any():
                warnings.append(f"Some delivery times exceed 3 hours")
        
        return errors, warnings
    
    def _check_completeness(self, df: pd.DataFrame, dataset_name: str) -> Tuple[List[str], List[str]]:
        """Check data completeness"""
        errors = []
        warnings = []
        
        # Minimum record count
        min_records = {
            'amazon_india_products': 1000,
            'flipkart_products': 1000,
            'indian_retail_sales': 5000,
            'realtime_sales_stream': 2000
        }
        
        if dataset_name in min_records:
            if len(df) < min_records[dataset_name]:
                warnings.append(f"Dataset has only {len(df)} records, expected at least {min_records[dataset_name]}")
        
        # Check regional coverage (should have multiple regions)
        if 'region' in df.columns:
            unique_regions = df['region'].nunique()
            if unique_regions < 3:
                warnings.append(f"Limited regional coverage: only {unique_regions} unique regions")
        
        return errors, warnings
    
    def _check_consistency(self, df: pd.DataFrame, dataset_name: str) -> Tuple[List[str], List[str]]:
        """Check data consistency"""
        errors = []
        warnings = []
        
        # Check timestamp consistency (no future dates)
        timestamp_cols = [col for col in df.columns if 'time' in col.lower() or 'date' in col.lower()]
        for col in timestamp_cols:
            if col in df.columns:
                try:
                    dates = pd.to_datetime(df[col])
                    future_dates = (dates > datetime.now()).sum()
                    if future_dates > 0:
                        warnings.append(f"Column '{col}' has {future_dates} future dates")
                except:
                    pass
        
        # Check categorical consistency
        if 'category' in df.columns:
            unique_categories = df['category'].nunique()
            if unique_categories > 50:
                warnings.append(f"High category cardinality: {unique_categories} unique values")
        
        return errors, warnings
    
    def _log_validation_result(self, result: ValidationResult):
        """Log validation results"""
        if result.passed:
            logger.info(f"✓ {result.dataset_name}: PASSED all {result.total_checks} checks")
        else:
            logger.warning(f"✗ {result.dataset_name}: FAILED {result.failed_checks}/{result.total_checks} checks")
            
        if result.errors:
            logger.error(f"   ERRORS:")
            for error in result.errors:
                logger.error(f"      - {error}")
        
        if result.warnings:
            logger.warning(f"   WARNINGS:")
            for warning in result.warnings:
                logger.warning(f"      - {warning}")
    
    def validate_all_datasets(self) -> Dict[str, ValidationResult]:
        """Validate all datasets in the database"""
        logger.info("\n" + "="*80)
        logger.info("STARTING DATA VALIDATION PIPELINE")
        logger.info("="*80)
        
        # Get all tables
        tables = self.conn.execute("SHOW TABLES").fetchall()
        table_names = [table[0] for table in tables]
        
        logger.info(f"\nFound {len(table_names)} datasets to validate")
        
        results = {}
        for table_name in table_names:
            result = self.validate_dataset(table_name)
            results[table_name] = result
            self.validation_results.append(result)
        
        self._print_summary(results)
        self._save_validation_report(results)
        
        return results
    
    def _print_summary(self, results: Dict[str, ValidationResult]):
        """Print validation summary"""
        logger.info("\n" + "="*80)
        logger.info("VALIDATION SUMMARY")
        logger.info("="*80)
        
        total_datasets = len(results)
        passed_datasets = sum(1 for r in results.values() if r.passed)
        failed_datasets = total_datasets - passed_datasets
        
        logger.info(f"\nTotal datasets validated: {total_datasets}")
        logger.info(f"✓ Passed: {passed_datasets}")
        logger.info(f"✗ Failed: {failed_datasets}")
        
        if failed_datasets > 0:
            logger.warning("\nDatasets with issues:")
            for name, result in results.items():
                if not result.passed:
                    logger.warning(f"   • {name}: {result.failed_checks} failed checks")
    
    def _save_validation_report(self, results: Dict[str, ValidationResult]):
        """Save validation report to database"""
        report_data = [r.to_dict() for r in results.values()]
        report_df = pd.DataFrame(report_data)
        
        # Save to DuckDB
        self.conn.execute("CREATE OR REPLACE TABLE validation_reports AS SELECT * FROM report_df")
        logger.info(f"\n💾 Validation report saved to database")
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()


class DataValidationPipeline:
    """Main validation pipeline orchestrator"""
    
    def __init__(self):
        self.validator = DataQualityValidator()
    
    def run(self):
        """Execute full validation pipeline"""
        try:
            results = self.validator.validate_all_datasets()
            
            # Check if any critical failures
            critical_failures = [r for r in results.values() if not r.passed and r.failed_checks > 2]
            
            if critical_failures:
                logger.error(f"\n⚠️  CRITICAL: {len(critical_failures)} datasets have serious quality issues")
                logger.error("Please review and fix before proceeding to feature engineering")
                return False
            else:
                logger.info(f"\n✅ Data validation completed successfully")
                logger.info("Safe to proceed to feature engineering phase")
                return True
                
        except Exception as e:
            logger.error(f"Validation pipeline failed: {str(e)}")
            raise
        finally:
            self.validator.close()


def main():
    """Main execution function"""
    pipeline = DataValidationPipeline()
    success = pipeline.run()
    
    if not success:
        logger.error("Validation failed - please address data quality issues")
        exit(1)


if __name__ == "__main__":
    main()
