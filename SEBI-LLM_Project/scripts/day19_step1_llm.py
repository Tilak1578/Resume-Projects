from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage

# Same model and settings as Day 18, just reached through LangChain
llm = ChatOllama(model="qwen3:1.7b", reasoning=False, num_predict=200, temperature=0)

reply = llm.invoke([
    SystemMessage(content="You are a concise assistant."),
    HumanMessage(content="In one sentence, what is a mutual fund NAV?"),
])

print("TYPE:", type(reply).__name__)
print("TEXT:", reply.content)
print("META:", reply.response_metadata.get("model"), "| tokens out:", reply.usage_metadata)