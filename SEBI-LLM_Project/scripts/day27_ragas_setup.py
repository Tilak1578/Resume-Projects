from langchain_ollama import ChatOllama
from langchain_huggingface import HuggingFaceEmbeddings
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper

judge_llm = LangchainLLMWrapper(ChatOllama(model="qwen3:1.7b", reasoning=False, temperature=0))
judge_embeddings = LangchainEmbeddingsWrapper(
    HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
)

print("Judge LLM and embeddings loaded successfully.")
print("LLM:", judge_llm)
print("Embeddings:", judge_embeddings)