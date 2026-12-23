# scripts/day28_verify_at1at2.py
from day19_step4_chain import rag_chain

result = rag_chain.invoke({"question": "What are the investment limits for mutual funds in AT1 and AT2 bonds?"})
print("STATUS:", result["status"])
print("ANSWER:", result["answer"])
print("\nCITED DOCS:")
for d in result["docs"]:
    print(f"  [{d.metadata['source_id']}] status={d.metadata['status']}  doc={d.metadata['doc_title']}  date={d.metadata['publication_date']}")