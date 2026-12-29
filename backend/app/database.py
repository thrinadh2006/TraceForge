import os
from pathlib import Path

from dotenv import load_dotenv

from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import declarative_base, sessionmaker


# BACKEND DIRECTORY
BASE_DIR = Path(__file__).resolve().parent.parent

# LOAD ENVIRONMENT VARIABLES
ENV_FILE = BASE_DIR / ".env"

load_dotenv(
    dotenv_path=ENV_FILE,
    override=False
)


# DATABASE CONFIGURATION
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:

    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_HOST = os.getenv("DB_HOST")
    DB_PORT = os.getenv("DB_PORT")
    DB_NAME = os.getenv("DB_NAME")

    required_variables = {
        "DB_USER": DB_USER,
        "DB_PASSWORD": DB_PASSWORD,
        "DB_HOST": DB_HOST,
        "DB_PORT": DB_PORT,
        "DB_NAME": DB_NAME
    }

    missing_variables = [
        key
        for key, value in required_variables.items()
        if not value
    ]

    if missing_variables:
        raise RuntimeError(
            "Missing database environment variables: "
            + ", ".join(missing_variables)
        )

    DATABASE_URL = URL.create(
        drivername="mysql+pymysql",
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=int(DB_PORT),
        database=DB_NAME
    )


# POSTGRESQL DRIVER COMPATIBILITY
if isinstance(DATABASE_URL, str):

    for prefix in ("postgresql://", "postgres://"):

        if DATABASE_URL.startswith(prefix):
            DATABASE_URL = (
                "postgresql+psycopg://"
                + DATABASE_URL[len(prefix):]
            )
            break


# DATABASE SSL CONFIGURATION
def get_database_connect_args():

    verify_cert = os.getenv(
        "DB_SSL_VERIFY_CERT",
        "false"
    ).lower() == "true"

    verify_identity = os.getenv(
        "DB_SSL_VERIFY_IDENTITY",
        "false"
    ).lower() == "true"

    ca_path = os.getenv("DB_SSL_CA")

    if not verify_cert and not verify_identity:
        return {}

    if not ca_path:
        raise RuntimeError(
            "DB_SSL_CA must be configured when database SSL "
            "verification is enabled."
        )

    ca_file = Path(ca_path)

    if not ca_file.is_file():
        raise RuntimeError(
            f"Database SSL certificate not found: {ca_file}"
        )

    return {
        "ssl_verify_cert": verify_cert,
        "ssl_verify_identity": verify_identity,
        "ssl_ca": str(ca_file)
    }


# DATABASE ENGINE
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args=get_database_connect_args()
)


# DATABASE SESSION
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# BASE MODEL
Base = declarative_base()


# DATABASE DEPENDENCY
def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()