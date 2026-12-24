import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Load environment variables
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

# Get database URL
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env")

# Create database engine
engine = create_engine(DATABASE_URL)

# Test connection
try:
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database();")
        )

        print("Database connected successfully!")
        print("Connected database:", result.scalar())

except Exception as error:
    print("Database connection failed!")
    print(error)