from fastapi import FastAPI

app = FastAPI(title="SEBI Mutual Fund Intelligence Copilot")

from typing import List, Optional
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, description="The question to ask the copilot.")
    final_k: int = Field(5, ge=1, le=10, description="Number of passages to use as context.")


class Source(BaseModel):
    source_id: str
    document_id: str
    citation: str
    rerank_score: float
    status: str


class AskResponse(BaseModel):
    status: str          # "answered" or "abstained"
    reason: str
    answer: str
    sources: List[Source] = []


class RetrieveRequest(BaseModel):
    question: str = Field(..., min_length=3)
    final_k: int = Field(5, ge=1, le=10)


class RetrieveResponse(BaseModel):
    sources: List[Source]
@app.get("/health")
def health():
    return {"status": "ok"}

from day19_step2_retriever import SebiRetriever
from day18_citations import format_citation

retriever = SebiRetriever(candidate_k=20, final_k=5)


def docs_to_sources(docs):
    sources = []
    for d in docs:
        sources.append(Source(
            source_id=d.metadata["source_id"],
            document_id=d.metadata["document_id"],
            citation=format_citation({**d.metadata, "text": d.page_content}),
            rerank_score=d.metadata["rerank_score"],
            status=d.metadata["status"],
        ))
    return sources


@app.post("/retrieve", response_model=RetrieveResponse)
def retrieve(req: RetrieveRequest):
    retriever.final_k = req.final_k
    docs = retriever.invoke(req.question)
    return RetrieveResponse(sources=docs_to_sources(docs))


from day19_step4_chain import rag_chain
import logging

logger = logging.getLogger("uvicorn.error")


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    try:
        result = rag_chain.invoke({"question": req.question})
    except Exception as e:
        logger.exception("RAG chain failed")
        return AskResponse(status="error", reason=str(e), answer="Something went wrong processing your question.", sources=[])

    sources = []
    if result["status"] == "answered":
        sources = docs_to_sources(result["docs"])

    return AskResponse(
        status=result["status"],
        reason=result["reason"],
        answer=result["answer"],
        sources=sources,
    )