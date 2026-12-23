import re
import ollama
from day14_rerank import search_with_rerank
from day18_citations import attach_metadata, assemble_context, format_citation, prefer_current

SYSTEM_PROMPT = """You are a SEBI mutual fund regulatory research assistant.
Answer using ONLY the provided context. Each passage is labelled with a source ID like [S1].
After every sentence that states a fact, add the source ID(s) it came from, e.g. "<factual claim> [S#]."
Only use source IDs that appear in the context. Never invent sources.
Sources marked HISTORICAL may be outdated: prefer current sources, and say so if you rely on a historical one.
If NONE of the provided passages address the topic of the question at all, reply exactly: INSUFFICIENT_EVIDENCE.
If at least one passage is on-topic, answer using what it says, even if it's only a partial answer, and cite it."""

CITE_RE = re.compile(r"\[(S\d+(?:,\s*S\d+)*)\]")

def extract_ids(sent):
    ids = []
    for group in CITE_RE.findall(sent):
        ids += re.findall(r"S\d+", group)
    return ids


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])|\n+", text)
    return [p.strip() for p in parts if len(p.strip()) > 20]


def support_score(sentence, chunk_text):
    """Share of the sentence's meaningful words (4+ letters) found in the passage."""
    sentence = CITE_RE.sub("", sentence)
    words = {w for w in re.findall(r"[a-z0-9]+", sentence.lower()) if len(w) > 3}
    if not words:
        return 1.0
    passage_words = set(re.findall(r"[a-z0-9]+", chunk_text.lower()))
    return len(words & passage_words) / len(words)


def verify_citations(answer, chunks, min_support=0.3):
    by_id = {c["source_id"]: c for c in chunks}
    sentences = split_sentences(answer)
    report = {"supported": 0, "invalid_ids": [], "uncited": [], "weak": [], "total_sentences": len(sentences)}
    for sent in sentences:
        ids = extract_ids(sent) 
        if not ids:
            report["uncited"].append(sent)
            continue
        report["invalid_ids"] += [i for i in ids if i not in by_id]
        real = [i for i in ids if i in by_id]
        if not real:
            continue
        best = max(support_score(sent, f"{by_id[i]['doc_title']} {by_id[i].get('section_title', '')} {by_id[i]['text']}")
                   for i in real)
        if best < min_support:
            report["weak"].append((round(best, 2), sent))
        else:
            report["supported"] += 1
    return report

MIN_RERANK = 0.0
ABSTAIN_MSG = "I can't answer this from the SEBI mutual fund documents in my knowledge base."


def call_llm(query, chunks, num_predict=400):
    user_prompt = (f"Context:\n{assemble_context(chunks)}\n\nQuestion: {query}\n\n"
                   "Answer using only the context, with a [S#] tag after every factual sentence.")
    response = ollama.chat(
        model="qwen3:1.7b",
        messages=[{"role": "system", "content": SYSTEM_PROMPT},
                  {"role": "user", "content": user_prompt}],
        think=False,
        options={"num_predict": num_predict, "temperature": 0, "seed": 42},
    )
    return response["message"]["content"]


def answer_with_guardrails(query, candidate_k=20, final_k=5):
    # Retrieve 2x, drop superseded passages, keep the best final_k
    chunks = prefer_current(
        attach_metadata(search_with_rerank(query, candidate_k=candidate_k, final_k=final_k * 2)),
        final_k,
    )

    # Layer 1: retrieval gate. Nothing relevant found, so don't even ask the LLM
    top = chunks[0]["rerank_score"] if chunks else float("-inf")
    if top < MIN_RERANK:
        return {"status": "abstained", "reason": f"layer 1: top rerank score {top:.2f} < {MIN_RERANK}",
                "answer": ABSTAIN_MSG, "chunks": chunks}

    # Layer 2: the model says the context doesn't answer it
    answer = call_llm(query, chunks)
    if "INSUFFICIENT_EVIDENCE" in answer:
        return {"status": "abstained", "reason": "layer 2: model found no supporting evidence",
                "answer": ABSTAIN_MSG, "chunks": chunks}

     # Layer 3: citation check
    report = verify_citations(answer, chunks)
    uncited_ratio = len(report["uncited"]) / report["total_sentences"] if report["total_sentences"] else 0
    if report["invalid_ids"] or report["supported"] == 0 or uncited_ratio > 0.4:
        return {"status": "abstained", "reason": f"layer 3: citation check failed {report}",
                "answer": ABSTAIN_MSG, "chunks": chunks, "raw_answer": answer}


if __name__ == "__main__":
    tests = [
        "What are the NAV computation norms for mutual funds?",
        "Which stock should I buy for quick profits this week?",
        "Which mutual fund scheme gave the highest returns in 2024?",
        # Step 6: questions where superseded MC-02 passages used to show up
        "What is the cut-off time for NAV applicability for liquid fund subscriptions?",
        "What are the investment limits for mutual funds in AT1 and AT2 bonds?",
    ]
    for q in tests:
        result = answer_with_guardrails(q)
        print("\n" + "=" * 80)
        print("Q:", q)
        print(f"STATUS: {result['status'].upper()}  ({result['reason']})")
        print("ANSWER:", result["answer"][:700])
        if result["status"] == "answered":
            cited = set(CITE_RE.findall(result["answer"]))
            for c in result["chunks"]:
                if c["source_id"] in cited:
                    print(f"   [{c['source_id']}] {c['status']:<10} {format_citation(c)}")
        if "raw_answer" in result:
            print("BLOCKED ANSWER WAS:", result["raw_answer"][:300])