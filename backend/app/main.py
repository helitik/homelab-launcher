import time
import logging

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from .config import ICONS_DIR
from .database import engine, Base
from .migrate import migrate_database, migrate_icons, migrate_icon_nullable
from .routes import router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Dashboard API", docs_url="/api/docs", openapi_url="/api/openapi.json")


@app.on_event("startup")
def startup():
    # Wait for MariaDB
    for attempt in range(30):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Database is ready")
            break
        except Exception:
            logger.info(f"Waiting for database... (attempt {attempt + 1}/30)")
            time.sleep(2)
    else:
        raise RuntimeError("Could not connect to database after 30 attempts")

    Base.metadata.create_all(bind=engine)
    migrate_database()
    migrate_icons()
    migrate_icon_nullable()


app.include_router(router)
app.mount("/icons", StaticFiles(directory=ICONS_DIR), name="icons")
