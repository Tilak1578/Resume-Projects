import csv
import re
import ollama
from sentence_transformers import SentenceTransformer, util

embedder = SentenceTransformer("all-MiniLM-L6-v2")

CITE_RE = re.compile(r"\[(S\d+)\]")


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])|\n+", text)
    return [p.strip() for p in parts if len(p.strip()) > 15]


def faithfulness(answer, context_text):
    """Fraction of answer sentences whose claims are backed by the retrieved context,
    judged by Qwen. This is a simplified RAGAS-style Faithfulness metric."""
    sentences = split_sentences(CITE_RE.sub("", answer))
    if not sentences:
        return None
    supported = 0
    for sent in sentences:
        prompt = (f"Context:\n{context_text[:2000]}\n\n"
                   f"Claim: \"{sent}\"\n\n"
                   "Is this claim directly supported by the context above? "
                   "Answer with exactly one word: YES or NO.")
        response = ollama.chat(model="qwen3:1.7b", messages=[{"role": "user", "content": prompt}],
                                think=False, options={"num_predict": 5})
        verdict = response["message"]["content"].strip().upper()
        if "YES" in verdict:
            supported += 1
    return supported / len(sentences)


def answer_relevancy(question, answer):
    """Cosine similarity between the question and the answer's embedding -
    does the answer actually address what was asked? (RAGAS-style Answer Relevancy)"""
    emb_q = embedder.encode(question, convert_to_tensor=True)
    emb_a = embedder.encode(answer, convert_to_tensor=True)
    return util.cos_sim(emb_q, emb_a).item()


if __name__ == "__main__":
    with open("data/processed/rag_eval_final.csv", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["system_status"].startswith("answered")]

    sample = rows[:15]  # limited subset, per the roadmap's CPU guidance
    print(f"Evaluating {len(sample)} answered questions...\n")

    results = []
    for i, row in enumerate(sample, 1):
        context = row.get("supporting_passage", "") or ""
        f_score = faithfulness(row["expected_answer"], context)
        r_score = answer_relevancy(row["question"], row["expected_answer"])
        results.append((row["id"], f_score, r_score))
        print(f"[{i}/{len(sample)}] {row['id']}  faithfulness={f_score}  relevancy={r_score:.3f}")

    valid_f = [f for _, f, _ in results if f is not None]
    print(f"\nMean faithfulness: {sum(valid_f)/len(valid_f):.3f}")
    print(f"Mean answer relevancy: {sum(r for _, _, r in results)/len(results):.3f}")