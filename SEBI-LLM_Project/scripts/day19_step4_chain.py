from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from langchain_ollama import ChatOllama

from day18_answer import SYSTEM_PROMPT, verify_citations, MIN_RERANK, ABSTAIN_MSG, CITE_RE
from day18_citations import assemble_context
from day19_step2_retriever import SebiRetriever
from day19_step3_prompt import docs_to_context

retriever = SebiRetriever(candidate_k=20, final_k=5)
llm = ChatOllama(model="qwen3:1.7b", reasoning=False, num_predict=400, temperature=0)

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "Context:\n{context}\n\nQuestion: {question}\n\n"
              "Answer using only the context, with a [S#] tag after every factual sentence."),
])


def retrieve_step(inputs):
    """Layer 1 guardrail: abstain if nothing relevant was retrieved."""
    docs = retriever.invoke(inputs["question"])
    top = docs[0].metadata["rerank_score"] if docs else float("-inf")
    return {"question": inputs["question"], "docs": docs, "top_score": top}


def generate_step(state):
    """Run the LLM, unless layer 1 already decided to abstain."""
    if state["top_score"] < MIN_RERANK:
        state["status"] = "abstained"
        state["reason"] = f"layer 1: top rerank score {state['top_score']:.2f} < {MIN_RERANK}"
        state["answer"] = ABSTAIN_MSG
        return state

    context = docs_to_context(state["docs"])
    messages = prompt.invoke({"context": context, "question": state["question"]})
    raw = llm.invoke(messages).content

    # Layer 2: model says there's no evidence
    if "INSUFFICIENT_EVIDENCE" in raw:
        state["status"] = "abstained"
        state["reason"] = "layer 2: model found no supporting evidence"
        state["answer"] = ABSTAIN_MSG
        return state

    # Layer 3: citation check, reusing the exact Day 18 verifier
    chunks = [{**d.metadata, "text": d.page_content} for d in state["docs"]]
    report = verify_citations(raw, chunks)
    if report["invalid_ids"] or report["supported"] == 0:
        state["status"] = "abstained"
        state["reason"] = f"layer 3: citation check failed {report}"
        state["answer"] = ABSTAIN_MSG
        state["raw_answer"] = raw
        return state

    state["status"] = "answered"
    state["reason"] = "passed all checks"
    state["answer"] = raw
    state["report"] = report
    return state


# The full chain: question in -> retrieve -> generate+guardrail -> result out
rag_chain = RunnableLambda(retrieve_step) | RunnableLambda(generate_step)


if __name__ == "__main__":
    tests = [
        "What are the NAV computation norms for mutual funds?",
        "Which stock should I buy for quick profits this week?",
    ]
    for q in tests:
        result = rag_chain.invoke({"question": q})
        print("\n" + "=" * 80)
        print("Q:", q)
        print(f"STATUS: {result['status'].upper()}  ({result['reason']})")
        print("ANSWER:", result["answer"][:700])
        if result["status"] == "answered":
            cited = set(CITE_RE.findall(result["answer"]))
            for d in result["docs"]:
                if d.metadata["source_id"] in cited:
                    print(f"   [{d.metadata['source_id']}] {d.metadata['document_id']} "
                          f"(rerank={d.metadata['rerank_score']:.2f})")