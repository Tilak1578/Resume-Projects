from sentence_transformers import CrossEncoder

model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

query = "What are the NAV computation norms for mutual funds?"
passages = [
    "9.1. Methodology of Computation of NAV. Mutual Funds/AMCs shall disclose the methodology adopted for the computation of NAV.",
    "The Trustee shall obtain the consent of the Unit holders by way of a postal ballot.",
    "Credit Default Swaps are permitted subject to conditions.",
]

pairs = [(query, p) for p in passages]
scores = model.predict(pairs)

for score, passage in zip(scores, passages):
    print(f"[{score:.4f}] {passage[:70]}")