from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    OPENAI_API_KEY: str
    COMPANY_NAME: str = 'TechNova Solutions, Inc.'
    INVOICES_DIR: str = 'data/invoices'
    REPORT_FILEPATH: str = 'data/invoices-report.xlsx'

    model_config = SettingsConfigDict(env_file='.env')

settings = Settings()


import os

COMPANIES_DB_PATH = os.getenv("COMPANIES_DB_PATH", "data/companies.json")
os.makedirs(os.path.dirname(COMPANIES_DB_PATH), exist_ok=True)
# 若文件不存在，初始化为空库
if not os.path.exists(COMPANIES_DB_PATH):
    with open(COMPANIES_DB_PATH, "w", encoding="utf-8") as f:
        f.write('{"version": 1, "companies": []}')

from app.config import settings
print("INVOICES_DIR from settings =", settings.INVOICES_DIR)
