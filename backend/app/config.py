import os

DB_USER = os.getenv("DB_USER", "dashboard")
DB_PASSWORD = os.getenv("DB_PASSWORD", "dashboard")
DB_HOST = os.getenv("DB_HOST", "db")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "dashboard")

DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

ICONS_DIR = os.getenv("ICONS_DIR", "/app/icons")
