import sys
from pathlib import Path

# Allow imports from project root
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]),
)

from app.storage.pdf_storage import (
    create_supabase_client,
)

from app.config import (
    SUPABASE_BUCKET_NAME,
)


supabase = create_supabase_client()

buckets = supabase.storage.list_buckets()

print("Available buckets:")

for bucket in buckets:
    print(
        f"- {bucket.name}"
    )

print(
    "\nConfigured bucket:",
    SUPABASE_BUCKET_NAME,
)