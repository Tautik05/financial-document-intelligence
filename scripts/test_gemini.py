import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)


from app.generation.llm import (
    create_llm,
)


def main() -> None:

    print("=" * 80)
    print("GEMINI GENERATION TEST")
    print("=" * 80)

    llm = create_llm()

    question = (
        "What was Microsoft's total "
        "revenue in fiscal year 2023?"
    )

    context = """
Microsoft's total revenue in fiscal year
2023 was $211,915 million, or $211.915 billion.
"""

    prompt = f"""
You are a financial document question-answering assistant.

Answer the user's question using ONLY the provided context.

If the answer cannot be determined from the context,
say that the information is not available in the
provided document.

Do not use outside knowledge.

Context:
{context}

Question:
{question}

Answer:
"""

    print("\nGenerating answer...\n")

    response = llm.invoke(prompt)

    print(response.content)

    print("\n" + "=" * 80)
    print("PASS: Gemini generation completed.")
    print("=" * 80)


if __name__ == "__main__":
    main()