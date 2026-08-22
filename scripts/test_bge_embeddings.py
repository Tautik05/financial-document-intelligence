import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)


from app.embeddings.bge import (
    create_embedding_model,
)


if __name__ == "__main__":

    print("=" * 80)
    print("BGE EMBEDDING TEST")
    print("=" * 80)

    embedding_model = (
        create_embedding_model()
    )

    texts = [
        "Microsoft revenue increased during fiscal year 2023.",
        "Microsoft reported strong cloud revenue growth.",
    ]

    print(
        "\nGenerating embeddings..."
    )

    document_embeddings = (
        embedding_model.embed_documents(
            texts
        )
    )

    query_embedding = (
        embedding_model.embed_query(
            "What happened to Microsoft's revenue?"
        )
    )

    print(
        f"Documents embedded: "
        f"{len(document_embeddings)}"
    )

    print(
        f"Embedding dimensions: "
        f"{len(document_embeddings[0])}"
    )

    print(
        f"Query dimensions: "
        f"{len(query_embedding)}"
    )

    print(
        "First vector preview:"
    )

    print(
        document_embeddings[0][:10]
    )

    print(
        "\nPASS: BGE embeddings generated successfully."
    )