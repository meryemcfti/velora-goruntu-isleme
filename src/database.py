
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# Projenin ana klasoru
BASE_DIR = Path(__file__).resolve().parent.parent

# Gizli veri tabani ayarlarini yukle
load_dotenv(BASE_DIR / ".env")


# PostgreSQL baglanti adresi
DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    host="127.0.0.1",
    port=int(os.environ["POSTGRES_PORT"]),
    database=os.environ["POSTGRES_DB"]
)


# Veri tabani motoru
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    echo=False
)


# Veri tabani oturumlari
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


# Veri tabani modellerinin temel sinifi
class Base(DeclarativeBase):
    pass


# FastAPI icin veri tabani oturumu
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
