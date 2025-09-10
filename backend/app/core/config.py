from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # API settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000  # Fixed to match deployment configuration
    debug: bool = True

    # Google Cloud settings - Updated with your actual project ID
    google_cloud_project_id: str = "nse-gcp-ema-tt-74522-sbx-1"  # Your actual GCP project ID
    gcs_bucket_name: str = "data_bucket_15"  # Your actual bucket name
    vertex_ai_location: str = "us-central1"

    # Vertex AI model settings - Using more widely available models
    vertex_ai_model: str = "gemini-1.0-pro"  # Changed to more widely available model
    gemini_temperature: float = 0.7
    gemini_max_output_tokens: int = 2048

    # Embedding model settings
    vertex_ai_embedding_model: str = "text-embedding-004"

    # Additional settings that might be in .env file
    google_application_credentials: Optional[str] = None
    secret_key: Optional[str] = None
    algorithm: Optional[str] = None
    access_token_expire_minutes: Optional[str] = None

    class Config:
        env_file = ".env"
        extra = "ignore"  # This allows extra fields in .env without validation errors

settings = Settings()
