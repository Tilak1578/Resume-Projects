import time
from google import genai

client = genai.Client()  # reads GEMINI_API_KEY from env automatically

# Step 1: list available models so we pick the exact right Flash model ID
print("=== Available models (filtered to 'flash') ===")
for m in client.models.list():
    if "flash" in m.name.lower():
        print(m.name)

MODEL_NAME = "models/gemini-3.5-flash-lite"

print(f"\n=== Calling {MODEL_NAME} ===")
start = time.perf_counter()
response = client.models.generate_content(
    model=MODEL_NAME,
    contents="Say hello in one short sentence and confirm you are working.",
)
elapsed = time.perf_counter() - start

print("Response text:", response.text)
print(f"Latency: {elapsed:.2f}s")

if response.usage_metadata:
    print("Prompt tokens:", response.usage_metadata.prompt_token_count)
    print("Response tokens:", response.usage_metadata.candidates_token_count)
    print("Total tokens:", response.usage_metadata.total_token_count)
else:
    print("No usage metadata returned.")