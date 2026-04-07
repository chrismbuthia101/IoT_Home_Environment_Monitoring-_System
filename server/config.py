"""
FastAPI Server Configuration
Settings loaded from environment variables with defaults
"""

import os
from typing import List
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings"""
    
    # MQTT Configuration
    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    mqtt_username: str = None
    mqtt_password: str = None
    mqtt_keepalive: int = 60
    mqtt_qos: int = 1
    
    # API Configuration
    api_port: int = 8000
    cors_origins: List[str] = ["http://localhost:3000"]
    
    # Supabase Configuration
    supabase_url: str = os.getenv("SUPABASE_URL")
    supabase_key: str = os.getenv("SUPABASE_PUBLISHABLE_KEY")
    
    # Alert Configuration
    alert_deduplication_window_seconds: int = 300
    alert_rule_cache_ttl_seconds: int = 60
    
    # Writer Configuration
    writer_batch_window_ms: int = 500
    writer_device_offline_timeout_seconds: int = 30
    
    # Logging
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# Global settings instance
settings = Settings()
