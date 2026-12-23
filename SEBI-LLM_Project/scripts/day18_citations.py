import csv

REGISTRY_PATH = "data/processed/document_registry.csv"


def load_registry(path=REGISTRY_PATH):
    with open(path, encoding="utf-8-sig") as f:
        return {row["document_id"]: row for row in csv.DictReader(f)}


REGISTRY = load_registry()


def attach_metadata(chunks):
    """Give each chunk a source ID (S1, S2...) and its registry info."""
    for i, c in enumerate(chunks, start=1):
        doc = REGISTRY.get(c["document_id"], {})
        c["source_id"] = f"S{i}"
        c["doc_title"] = doc.get("title", "Unknown document")
        c["circular_number"] = doc.get("circular_number") or None
        c["publication_date"] = doc.get("publication_date") or None
        c["status"] = doc.get("status", "unknown")
        c["superseded_by"] = doc.get("superseded_by") or None
    return chunks


def format_citation(c):
    """Human-readable citation, e.g. for the sources list under an answer."""
    ref = c["circular_number"] or f"{c['doc_title']} ({c['publication_date']})"
    pages = (f"p.{c['page_start']}" if c["page_start"] == c["page_end"]
             else f"pp.{c['page_start']}-{c['page_end']}")
    cite = f"{ref}, Section {c.get('section_number')}, {pages}"
    if c["status"] == "superseded":
        cite += f"  [SUPERSEDED by {c['superseded_by']}]"
    elif c["status"] == "historical":
        cite += "  [HISTORICAL - verify still in force]"
    return cite


def assemble_context(chunks):
    """Context block for the LLM: each passage labelled with its source ID."""
    blocks = []
    for c in chunks:
        header = f"[{c['source_id']}] {c['document_id']} | {format_citation(c)}"
        blocks.append(f"{header}\n{c['text']}")
    return "\n\n---\n\n".join(blocks)


def prefer_current(chunks, final_k=5):
    """Drop superseded passages (a newer version exists), keep reranker order, renumber S1..Sn."""
    kept = [c for c in chunks if c["status"] != "superseded"] or chunks
    kept = kept[:final_k]
    for i, c in enumerate(kept, start=1):
        c["source_id"] = f"S{i}"
    return kept

if __name__ == "__main__":
    from day14_rerank import search_with_rerank

    chunks = search_with_rerank("What are the NAV computation norms for mutual funds?",
                                candidate_k=20, final_k=5)
    chunks = attach_metadata(chunks)
    for c in chunks:
        print(f"[{c['source_id']}] {format_citation(c)}  (rerank={c['rerank_score']:.2f})")