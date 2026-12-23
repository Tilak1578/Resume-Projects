from langchain_core.prompts import ChatPromptTemplate
from day18_answer import SYSTEM_PROMPT
from day18_citations import assemble_context
from day19_step2_retriever import SebiRetriever

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "Context:\n{context}\n\nQuestion: {question}\n\n"
              "Answer using only the context, with a [S#] tag after every factual sentence."),
])


def docs_to_context(docs):
    """Rebuild the dict shape assemble_context expects from our Day18 code,
    since LangChain Documents store the passage in page_content, not 'text'."""
    chunks = [{**d.metadata, "text": d.page_content} for d in docs]
    return assemble_context(chunks)


if __name__ == "__main__":
    retriever = SebiRetriever(final_k=5)
    question = "What are the NAV computation norms for mutual funds?"
    docs = retriever.invoke(question)
    context = docs_to_context(docs)

    messages = prompt.invoke({"context": context, "question": question})
    for m in messages.to_messages():
        print(f"--- {m.type} ---")
        print(m.content[:500])
        print()