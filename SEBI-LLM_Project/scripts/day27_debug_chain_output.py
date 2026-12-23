# scripts/day27_debug_chain_output.py
from day19_step4_chain import rag_chain

result = rag_chain.invoke({"question": "How is NAV calculated?"})
print("TYPE:", type(result))
print("KEYS:", result.keys() if hasattr(result, "keys") else "n/a")
print(result)