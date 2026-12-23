import json
from pathlib import Path

from day11_dense_retrieve import dense_retrieve
from day12_bm25_retrieve import bm25_retrieve
from day13_hybrid_retrieve import hybrid_retrieve
from day14_rerank import search_with_rerank

with open("data/processed/ground_truth.json", encoding="utf-8") as f:
    ground_truth = json.load(f)


def chunk_matches(chunk, gt):
    return (
        chunk["document_id"] == gt["expected_document_id"]
        and chunk["section_number"] == gt["expected_section_number"]
    )


def evaluate_method(name, retrieve_fn, top_k=10):
    """retrieve_fn(question, top_k) -> list of result dicts with document_id/section_number."""
    hits_at_5 = 0
    hits_at_10 = 0
    reciprocal_ranks = []

    for gt in ground_truth:
        results = retrieve_fn(gt["question"], top_k)
        rank_found = None
        for i, r in enumerate(results, start=1):
            if chunk_matches(r, gt):
                rank_found = i
                break

        if rank_found is not None:
            reciprocal_ranks.append(1.0 / rank_found)
            if rank_found <= 5:
                hits_at_5 += 1
            if rank_found <= 10:
                hits_at_10 += 1
        else:
            reciprocal_ranks.append(0.0)

    n = len(ground_truth)
    print(f"\n-- {name} --")
    print(f"  Hit Rate@5:  {hits_at_5}/{n} = {hits_at_5/n:.1%}")
    print(f"  Hit Rate@10: {hits_at_10}/{n} = {hits_at_10/n:.1%}")
    print(f"  MRR:         {sum(reciprocal_ranks)/n:.4f}")


if __name__ == "__main__":
    evaluate_method("Dense", lambda q, k: dense_retrieve(q, top_k=k))
    evaluate_method("BM25", lambda q, k: bm25_retrieve(q, top_k=k))
    evaluate_method("Hybrid (RRF)", lambda q, k: hybrid_retrieve(q, top_k=k))
    evaluate_method("Hybrid + Reranked", lambda q, k: search_with_rerank(q, candidate_k=20, final_k=k))