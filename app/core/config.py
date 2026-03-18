from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "OctoQuent"
    API_V1_STR: str = "/api/v1"
    
    # Database
    POSTGRES_SERVER: str = "127.0.0.1:15432"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "123456"
    POSTGRES_DB: str = "steadyalpha"

    JSL_USERNAME: str = "18012145277"
    JSL_PASSWORD: str = "757575hcc"
    JSL_COOKIE: str = ""
    JSL_HEADLESS: bool = True
    JSL_MANUAL_LOGIN: bool = False
    
    # Scheduler
    TIMEZONE: str = "Asia/Shanghai"

    SECRET_KEY: str = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    class Config:
        env_file = ".env"

settings = Settings()
