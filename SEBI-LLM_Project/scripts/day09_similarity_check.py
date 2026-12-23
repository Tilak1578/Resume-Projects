from sentence_transformers import SentenceTransformer
import numpy as np

model = SentenceTransformer("all-MiniLM-L6-v2")

sentences = {
    "esg_a": "SEBI has mandated the top 1,000 listed companies to make ESG disclosures.",
    "esg_b": "Companies must submit Business Responsibility and Sustainability Reports under SEBI's ESG framework.",  # should be similar to esg_a
    "nav": "The Net Asset Value of a mutual fund scheme shall be calculated on every business day.",  # unrelated topic
}

embeddings = {k: model.encode(v) for k, v in sentences.items()}

def cosine_sim(a, b):
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

print("esg_a vs esg_b (both about ESG disclosures, expect HIGH similarity):")
print(f"  {cosine_sim(embeddings['esg_a'], embeddings['esg_b']):.4f}")

print("\nesg_a vs nav (ESG vs. NAV calculation, expect LOW similarity):")
print(f"  {cosine_sim(embeddings['esg_a'], embeddings['nav']):.4f}")

print("\nesg_b vs nav (expect LOW similarity):")
print(f"  {cosine_sim(embeddings['esg_b'], embeddings['nav']):.4f}")