"""
SQLite database engine + session helper.
Swap DATABASE_URL for a Postgres/MySQL URL in production without
changing any other code, since SQLModel abstracts the dialect.
"""
from sqlmodel import SQLModel, create_engine, Session

DATABASE_URL = "sqlite:///./resume_screener.db"

engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False})


def init_db():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
