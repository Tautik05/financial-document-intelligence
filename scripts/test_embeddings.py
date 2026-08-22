import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)



from app.embeddings.gemini import (
    create_embedding_model,
)


if __name__ == "__main__":

    embeddings = create_embedding_model()

    texts = [
        "Revenue increased significantly during the fiscal year.",
        "Operating income declined due to higher operating expenses.",
    ]

    vectors = embeddings.embed_documents(
        texts
    )

    print("=" * 80)
    print("GEMINI EMBEDDING TEST")
    print("=" * 80)

    print(
        f"Texts embedded: {len(vectors)}"
    )

    print(
        f"Embedding dimensions: "
        f"{len(vectors[0])}"
    )

    print(
        f"First vector preview: "
        f"{vectors[0][:10]}"
    )

    print(
        "\nPASS: Gemini embeddings generated successfully."
    )