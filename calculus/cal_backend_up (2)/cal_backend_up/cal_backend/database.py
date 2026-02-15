
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import config

# Cleaned and verified connection string
DATABASE_URL = f"postgresql://{config.DB_USER}:{config.DB_PASS}@{config.DB_HOST}/{config.DB_NAME}"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
