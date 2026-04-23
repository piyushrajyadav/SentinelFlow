from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    supabase_url: str
    supabase_key: str
    database_url: str
    temporal_host: str = "localhost:7233"
    temporal_namespace: str = "default"
    temporal_task_queue: str = "order-supervisor"
    groq_api_key: str
    gemini_api_key: str

    class Config:
        env_file = "../.env"
        extra = "ignore"


settings = Settings()
