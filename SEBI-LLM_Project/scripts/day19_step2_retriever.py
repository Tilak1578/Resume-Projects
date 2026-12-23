from typing import List
from pydantic import Field
from langchain_core.retrievers import BaseRetriever
from langchain_core.documents import Document

from day14_rerank import search_with_rerank
from day18_citations import attach_metadata, prefer_current


class SebiRetriever(BaseRetriever):
    """LangChain wrapper around our own hybrid-search + rerank + citation pipeline.
    Nothing clever happens here - it just calls the Day 14/18 functions and
    reshapes the result into LangChain's Document format."""

    candidate_k: int = 20
    final_k: int = 5

    def _get_relevant_documents(self, query: str, *, run_manager=None) -> List[Document]:
        chunks = search_with_rerank(query, candidate_k=self.candidate_k, final_k=self.final_k * 2)
        chunks = attach_metadata(chunks)
        chunks = prefer_current(chunks, self.final_k)

        docs = []
        for c in chunks:
            text = c.pop("text")
            docs.append(Document(page_content=text, metadata=c))
        return docs


if __name__ == "__main__":
    retriever = SebiRetriever(final_k=5)
    docs = retriever.invoke("What are the NAV computation norms for mutual funds?")
    for d in docs:
        print(f"[{d.metadata['source_id']}] {d.metadata['document_id']} "
              f"(rerank={d.metadata['rerank_score']:.2f})")
        print("  ", d.page_content[:120].replace("\n", " "), "...")