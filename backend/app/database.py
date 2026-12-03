
from pathlib import Path

from sqlalchemy import event
from sqlmodel import Session, create_engine


# Main application data directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIRECTORY = PROJECT_ROOT / "DaniClip-Data"
DATA_DIRECTORY.mkdir(parents=True, exist_ok=True)

# SQLite database location
DATABASE_FILE = DATA_DIRECTORY / "daniclip.db"

DATABASE_URL = f"sqlite:///{DATABASE_FILE.as_posix()}"

# Create database engine
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)


# Enable foreign key protection on every SQLite connection
@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


# Database session generator
def get_session():
    with Session(engine) as session:
        yield session
