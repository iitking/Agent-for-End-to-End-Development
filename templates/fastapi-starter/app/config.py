import os
from pydantic import BaseModel


class AppSettings(BaseModel):
    app_name: str = "Starter App"
    environment: str = os.getenv("ENVIRONMENT", "development")
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    port: int = int(os.getenv("PORT", "8000"))


settings = AppSettings()
