import sys
from pathlib import Path


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
    )
)


from app.generation.llm import (
    load_llm,
    generate_response,
)


if __name__ == "__main__":

    print("=" * 80)
    print("LOCAL LLM TEST")
    print("=" * 80)

    tokenizer, model = load_llm()

    prompt = """
You are a financial assistant.

Answer the following question concisely.

Question:
What is revenue?

Answer:
"""

    print(
        "\nGenerating response..."
    )

    response = generate_response(
        tokenizer=tokenizer,
        model=model,
        prompt=prompt,
        max_new_tokens=100,
    )

    print(
        "\n" + "=" * 80
    )

    print("MODEL RESPONSE")

    print("=" * 80)

    print(response)

    print(
        "\n" + "=" * 80
    )

    print(
        "PASS: Local LLM generation "
        "completed successfully."
    )