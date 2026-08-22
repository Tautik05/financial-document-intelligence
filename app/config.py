import os

from dotenv import load_dotenv


load_dotenv()


GOOGLE_API_KEY = os.getenv(
    "GOOGLE_API_KEY"
)

PINECONE_API_KEY = os.getenv(
    "PINECONE_API_KEY"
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

    if missing:
        raise RuntimeError(
            "Missing required environment "
            f"variables: {', '.join(missing)}"
        )