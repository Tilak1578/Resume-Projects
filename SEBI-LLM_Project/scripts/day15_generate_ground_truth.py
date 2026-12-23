import json
import random
import re
from pathlib import Path
from collections import defaultdict

random.seed(42)

with open("data/processed/chunks_final.jsonl", encoding="utf-8") as f:
    chunks = [json.loads(line) for line in f]

BOILERPLATE_PATTERNS = re.compile(
    r"(come into force|exercise of powers|is issued in exercise|"
    r"shall come into force|link for accessing faqs|annexures to master circular)",
    re.IGNORECASE,
)


def is_mostly_ascii(text, threshold=0.9):
    ascii_chars = sum(1 for ch in text if ord(ch) < 128)
    return len(text) > 0 and ascii_chars / len(text) >= threshold


candidates = [
    c for c in chunks
    if c.get("section_title")
    and c["section_title"] not in ("Preamble",)
    and 10 <= len(c["section_title"]) <= 80
    and c["char_count"] >= 150
    and is_mostly_ascii(c["section_title"])
    and not BOILERPLATE_PATTERNS.search(c["section_title"])
]

print(f"Eligible chunks: {len(candidates)} out of {len(chunks)} total")

by_doc = defaultdict(list)
for c in candidates:
    by_doc[c["document_id"]].append(c)

sampled = []
docs = list(by_doc.keys())
random.shuffle(docs)
per_doc_target = 3
for doc_id in docs:
    picks = random.sample(by_doc[doc_id], min(per_doc_target, len(by_doc[doc_id])))
    sampled.extend(picks)

random.shuffle(sampled)

# deduplicate by (document_id, section_title) BEFORE trimming
seen_titles = set()
deduped = []
for c in sampled:
    key = (c["document_id"], c["section_title"])
    if key not in seen_titles:
        seen_titles.add(key)
        deduped.append(c)
sampled = deduped

sampled = sampled[:70]

print(f"Sampled {len(sampled)} chunks across {len(set(c['document_id'] for c in sampled))} documents")

ground_truth = []
for c in sampled:
    title = c["section_title"].strip().rstrip(".:")
    question = f"What does SEBI say about {title.lower()}?"
    ground_truth.append({
        "question": question,
        "expected_document_id": c["document_id"],
        "expected_section_number": c["section_number"],
        "section_title": c["section_title"],
        "text_preview": c["text"][:200],
    })

# final safety net: remove any exact-duplicate questions that slipped through
seen_questions = set()
final_list = []
for g in ground_truth:
    if g["question"] not in seen_questions:
        seen_questions.add(g["question"])
        final_list.append(g)
ground_truth = final_list
print(f"After removing exact-duplicate questions: {len(ground_truth)} remain")

out_path = Path("data/processed/ground_truth.json")
out_path.write_text(json.dumps(ground_truth, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Saved -> {out_path}")