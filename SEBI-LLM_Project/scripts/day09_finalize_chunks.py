import json
import sys
from pathlib import Path
from transformers import AutoTokenizer
from sentence_transformers import SentenceTransformer

sys.path.insert(0, str(Path(__file__).parent))  # let us import day07/day08 scripts
from day07_chunk_recursive import recursive_split

tokenizer = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")

_st_model = SentenceTransformer("all-MiniLM-L6-v2")
USABLE_LEN = _st_model.max_seq_length - 2   # real embedding model limit (256), minus [CLS]/[SEP]

# recursive_split works on characters; ~4 chars/token is a safe rough estimate
# for English text, so aim well under the real limit to leave margin
TARGET_CHARS = int(USABLE_LEN * 3.2)


def finalize_chunk(chunk, target_chars=None, depth=0):
    """Return a list of 1+ final chunk dicts from one section-aware chunk,
    splitting further (and tighter, if needed) until everything fits."""
    text = chunk["text"]
    n_tokens = len(tokenizer.tokenize(text)) if text else 0

    if n_tokens <= USABLE_LEN or depth > 5:
        out = dict(chunk)
        out["sub_chunk_index"] = 0
        out["token_count"] = n_tokens
        return [out]

    # tighten the character budget each retry: start generous, shrink if needed
    if target_chars is None:
        target_chars = TARGET_CHARS
    else:
        target_chars = int(target_chars * 0.7)  # shrink by 30% each retry

    pieces = recursive_split(text, chunk_size=target_chars, overlap=100)
    results = []
    for i, piece in enumerate(pieces):
        piece_tokens = len(tokenizer.tokenize(piece))
        if piece_tokens > USABLE_LEN:
            # this piece is STILL too big -> recurse with a tighter budget
            sub_chunk = dict(chunk)
            sub_chunk["text"] = piece
            results.extend(finalize_chunk(sub_chunk, target_chars, depth + 1))
        else:
            out = dict(chunk)
            out["text"] = piece
            out["sub_chunk_index"] = i
            out["token_count"] = piece_tokens
            results.append(out)
    return results


def main():
    in_path = Path("data/processed/chunks_parent_child.jsonl")
    out_path = Path("data/processed/chunks_final.jsonl")

    total_in = 0
    total_out = 0
    still_oversized = 0

    with open(in_path, encoding="utf-8") as fin, open(out_path, "w", encoding="utf-8") as fout:
        for line in fin:
            chunk = json.loads(line)
            total_in += 1
            for final in finalize_chunk(chunk):
                if final["token_count"] > USABLE_LEN:
                    still_oversized += 1
                fout.write(json.dumps(final, ensure_ascii=False) + "\n")
                total_out += 1

    print(f"Input chunks: {total_in}")
    print(f"Output chunks: {total_out}")
    print(f"Still oversized after splitting: {still_oversized}")


if __name__ == "__main__":
    main()