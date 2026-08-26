import os

from dotenv import load_dotenv


load_dotenv()


GOOGLE_API_KEY = os.getenv(
    "GOOGLE_API_KEY"
)

PINECONE_API_KEY = os.getenv(
    "PINECONE_API_KEY"
)

DATABASE_URL = os.getenv(
    "DATABASE_URL"
)

SUPABASE_URL = os.getenv(
    "SUPABASE_URL"
)

SUPABASE_SECRET_KEY = os.getenv(
    "SUPABASE_SECRET_KEY"
)

SUPABASE_BUCKET_NAME = os.getenv(
    "SUPABASE_BUCKET_NAME"
)


def validate_settings() -> None:
    """
    Validate required environment variables.
    """

    missing = []

    if not GOOGLE_API_KEY:
        missing.append(
            "GOOGLE_API_KEY"
        )

    if not PINECONE_API_KEY:
        missing.append(
            "PINECONE_API_KEY"
        )

    if not DATABASE_URL:
        missing.append(
            "DATABASE_URL"
        )

    if not SUPABASE_URL:
        missing.append("SUPABASE_URL")

    if not SUPABASE_SECRET_KEY:
        missing.append("SUPABASE_SECRET_KEY")

    if not SUPABASE_BUCKET_NAME:
        missing.append(
            "SUPABASE_BUCKET_NAME"
        )

    if missing:
        raise RuntimeError(
            "Missing required environment "
            f"variables: {', '.join(missing)}"
        )