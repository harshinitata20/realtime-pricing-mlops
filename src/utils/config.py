"""
Configuration management for PriceSurge-X
"""
import os
from pathlib import Path
from typing import Dict, Any, List
import yaml
from dotenv import load_dotenv
from loguru import logger

# Load environment variables
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent.parent.parent
CONFIG_DIR = BASE_DIR / "config"
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"


class Config:
    """Central configuration manager"""
    
    def __init__(self):
        self.config = self._load_yaml_config()
        self._setup_directories()
        
    def _load_yaml_config(self) -> Dict[str, Any]:
        """Load configuration from YAML"""
        config_path = CONFIG_DIR / "config.yaml"
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def _setup_directories(self):
        """Create necessary directories"""
        directories = [
            DATA_DIR / "raw",
            DATA_DIR / "processed",
            MODELS_DIR / "production",
            BASE_DIR / "logs"
        ]
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    # Project Configuration
    @property
    def project_name(self) -> str:
        return self.config['project']['name']
    
    @property
    def project_version(self) -> str:
        return self.config['project']['version']
    
    # Data Configuration
    @property
    def raw_data_dir(self) -> Path:
        return DATA_DIR / self.config['data']['raw_dir'].split('/')[-1]
    
    @property
    def processed_data_dir(self) -> Path:
        return DATA_DIR / self.config['data']['processed_dir'].split('/')[-1]
    
    @property
    def database_path(self) -> Path:
        return BASE_DIR / self.config['data']['database_path']
    
    @property
    def datasets_config(self) -> List[Dict]:
        return self.config['data']['datasets']
    
    # Model Configuration
    @property
    def model_algorithms(self) -> List[Dict]:
        return self.config['models']['pricing']['algorithms']
    
    @property
    def fairness_constraints(self) -> Dict:
        return self.config['models']['fairness_constraints']
    
    @property
    def rollback_conditions(self) -> Dict:
        return self.config['models']['rollback_conditions']
    
    # API Configuration
    @property
    def api_host(self) -> str:
        return os.getenv('API_HOST', self.config['api']['host'])
    
    @property
    def api_port(self) -> int:
        return int(os.getenv('API_PORT', self.config['api']['port']))
    
    # MLflow Configuration
    @property
    def mlflow_tracking_uri(self) -> str:
        return os.getenv('MLFLOW_TRACKING_URI', 
                        self.config['mlflow']['tracking_uri'])
    
    @property
    def mlflow_experiment_name(self) -> str:
        return os.getenv('MLFLOW_EXPERIMENT_NAME',
                        self.config['mlflow']['experiment_name'])
    
    # Regional Configuration
    @property
    def indian_regions(self) -> List[Dict]:
        return self.config['regions']['india']
    
    @property
    def region_names(self) -> List[str]:
        return [r['name'] for r in self.indian_regions]
    
    # Feature Configuration
    @property
    def feature_config(self) -> Dict:
        return self.config['features']['engineering']
    
    # Monitoring Configuration
    @property
    def monitoring_metrics(self) -> List[str]:
        return self.config['monitoring']['metrics']
    
    @property
    def monitoring_alerts(self) -> List[Dict]:
        return self.config['monitoring']['alerts']


# Global config instance
config = Config()

logger.info(f"Configuration loaded for {config.project_name} v{config.project_version}")
