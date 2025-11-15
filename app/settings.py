import os

class Settings:
    POSTGRES_URL: str = os.getenv('POSTGRES_URL')
    REDIS_URL: str = os.getenv('REDIS_URL')


settings = Settings()

