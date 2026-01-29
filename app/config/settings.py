import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# 1. Load .env file explicitly
load_dotenv()

CURRENT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = CURRENT_DIR / "settings.yaml"
BASE_DIR = CURRENT_DIR.parent.parent

# --- Pydantic Models ---

class DatabaseConfig(BaseModel):
    # Field(..., env=...) works automatically only with BaseSettings,
    # but here we manually merge, so just simple type hints are fine.
    host: str
    port: int
    user: str
    password: str
    name: str
    pool_size: int = 10

    @property
    def url(self) -> str:
        """Generates URL for SQLAlchemy (asyncmy)"""
        auth = f"{self.user}:{self.password}" if self.password else self.user
        return f"mysql+asyncmy://{auth}@{self.host}:{self.port}/{self.name}"

class ScraperConfig(BaseModel):
    base_url: str
    flaresolverr_url: str
    timeout: int
    max_retries: int
    delay_min: float
    delay_max: float
    concurrency: int
    headers: Dict[str, str]

class ApiConfig(BaseModel):
    host: str
    port: int
    secret_token: str

class Settings(BaseModel):
    project_name: str
    version: str
    debug: bool = False
    database: DatabaseConfig
    scraper: ScraperConfig
    api: ApiConfig

# --- Loader Logic ---

def load_settings() -> Settings:
    """
    Loads settings from YAML and overrides them with Environment Variables.
    Priority: ENV > YAML
    """
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"Configuration file not found at {CONFIG_PATH}")

    # 1. Read YAML
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    if os.getenv("FLARESOLVERR_URL"):
        config["scraper"]["flaresolverr_url"] = os.getenv("FLARESOLVERR_URL")
    
    # Database Overrides
    if os.getenv("DB_HOST"):
        config["database"]["host"] = os.getenv("DB_HOST")
    if os.getenv("DB_PORT"):
        config["database"]["port"] = int(os.getenv("DB_PORT"))
    if os.getenv("DB_USER"):
        config["database"]["user"] = os.getenv("DB_USER")
    if os.getenv("DB_PASS"):
        config["database"]["password"] = os.getenv("DB_PASS")
    if os.getenv("DB_NAME"):
        config["database"]["name"] = os.getenv("DB_NAME")

    # API Security Override
    if os.getenv("API_TOKEN"):
        config["api"]["secret_token"] = os.getenv("API_TOKEN")

    try:
        # 3. Validate and create Settings object
        settings = Settings(**config)
        return settings
    except Exception as e:
        print(f"❌ Configuration Error: {e}")
        raise

settings = load_settings()