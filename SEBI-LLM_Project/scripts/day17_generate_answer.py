import ollama
from day17_context_assembly import assemble_context
from day14_rerank import search_with_rerank

SYSTEM_PROMPT = """You are a SEBI mutual fund regulatory research assistant.
Answer questions using only the provided regulatory context. Do not invent
requirements or citations. For every material claim, provide the circular
number (document ID), section, and page. If the context does not support
an answer, say so explicitly rather than guessing."""


def generate_answer(query, candidate_k=20, final_k=5, num_predict=400):
    chunks = search_with_rerank(query, candidate_k=candidate_k, final_k=final_k)
    context = assemble_context(chunks)

    user_prompt = f"""Context:
{context}

Question: {query}

Answer the question using only the context above, citing document ID, section, and page for each claim."""

    response = ollama.chat(
        model="qwen3:1.7b",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        think=False,
        options={"num_predict": num_predict},
    )
    return response["message"]["content"], chunks


if __name__ == "__main__":
    query = "What are the NAV computation norms for mutual funds?"
    answer, chunks = generate_answer(query)

    print("=== Retrieved sources ===")
    for i, c in enumerate(chunks, start=1):
        print(f"[{i}] {c['document_id']} Section {c.get('section_number')} - {c.get('section_title')}")

    print("\n=== Answer ===")
    print(answer)

    print("\n\n=== Out-of-scope test ===")
    oos_query = "Which mutual fund scheme gave the highest returns in 2024?"
    oos_answer, oos_chunks = generate_answer(oos_query)

    print("Retrieved sources:")
    for i, c in enumerate(oos_chunks, start=1):
        print(f"[{i}] {c['document_id']} Section {c.get('section_number')} - {c.get('section_title')}")

    print("\nAnswer:")
    print(oos_answer)