# - Engine → Database connection management.
# - Base → Structure for defining database tables.
# - Session → Performs database operations such as INSERT,
# SELECT, UPDATE and DELETE.
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# - sqlite → We are using SQLite.
# - :/// → Indicates a relative file-based database URL.
# - ./ → Current working directory.
# - chat_history.db → Database filename
DATABASE_URL = "sqlite:///./chat_history.db"

# Create database engine connects your application to SQLite.
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# Create database sessions --SessionLocal creates database sessions for queries and inserts.
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base- parent class for database models
Base = declarative_base()


# Dependency for FastAPI routes.... opens a session for an API request and closes it afterward.
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
