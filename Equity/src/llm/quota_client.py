import hashlib
import json
import os
import time
from collections import deque
from pathlib import Path

from google import genai
from google.genai import errors as genai_errors

CACHE_PATH = Path("local_data/gemini_cache.json")
RPM_LIMIT = 15
RPD_LIMIT = 500
MAX_RETRIES = 4
BASE_BACKOFF = 2.0  # seconds
REQUEST_TIMEOUT = 30  # seconds (best-effort; SDK call itself is blocking)


class QuotaAwareGeminiClient:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.client = genai.Client()
        self.cache = self._load_cache()
        self.minute_window = deque()  # timestamps of calls in the last 60s
        self.day_count = 0
        self.day_start = time.time()

    def _load_cache(self) -> dict:
        if CACHE_PATH.exists():
            return json.loads(CACHE_PATH.read_text())
        return {}

    def _save_cache(self):
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(json.dumps(self.cache, indent=2))

    @staticmethod
    def _normalize(question: str) -> str:
        return " ".join(question.lower().strip().split())

    @staticmethod
    def _cache_key(question: str, model_name: str) -> str:
        norm = QuotaAwareGeminiClient._normalize(question)
        return hashlib.sha256(f"{model_name}:{norm}".encode()).hexdigest()

    def _check_rate_limit(self):
        now = time.time()
        # reset daily counter every 24h
        if now - self.day_start > 86400:
            self.day_count = 0
            self.day_start = now
        if self.day_count >= RPD_LIMIT:
            raise RuntimeError(f"Daily request limit ({RPD_LIMIT}) reached. Try again tomorrow.")

        # enforce RPM by waiting if the window is full
        while self.minute_window and now - self.minute_window[0] > 60:
            self.minute_window.popleft()
        if len(self.minute_window) >= RPM_LIMIT:
            wait = 60 - (now - self.minute_window[0]) + 0.1
            print(f"   [rate limit] at {RPM_LIMIT} RPM, waiting {wait:.1f}s...")
            time.sleep(max(wait, 0))

    def generate(self, question: str, **kwargs) -> dict:
        key = self._cache_key(question, self.model_name)
        if key in self.cache:
            return {"text": self.cache[key], "cached": True, "error": None}

        self._check_rate_limit()

        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=question,
                    **kwargs,
                )
                self.minute_window.append(time.time())
                self.day_count += 1

                if not response or not getattr(response, "text", None):
                    return {"text": None, "cached": False, "error": "Malformed response: no text returned"}

                self.cache[key] = response.text
                self._save_cache()
                return {"text": response.text, "cached": False, "error": None}

            except genai_errors.ClientError as e:
                if "429" in str(e) or getattr(e, "code", None) == 429:
                    backoff = BASE_BACKOFF * (2 ** attempt)
                    print(f"   [429] retrying in {backoff:.1f}s (attempt {attempt + 1}/{MAX_RETRIES})")
                    time.sleep(backoff)
                    last_error = e
                    continue
                return {"text": None, "cached": False, "error": f"ClientError: {e}"}

            except genai_errors.ServerError as e:
                backoff = BASE_BACKOFF * (2 ** attempt)
                print(f"   [5xx] retrying in {backoff:.1f}s (attempt {attempt + 1}/{MAX_RETRIES})")
                time.sleep(backoff)
                last_error = e
                continue

            except Exception as e:
                return {"text": None, "cached": False, "error": f"Unexpected error: {type(e).__name__}: {e}"}

        return {"text": None, "cached": False, "error": f"Exhausted retries. Last error: {last_error}"}


if __name__ == "__main__":
    qc = QuotaAwareGeminiClient("models/gemini-3.5-flash-lite")

    burst_questions = [
        "What is 2 + 2?",
        "What is 2 + 2?",  # repeated -- should hit cache second time
        "Name one Indian stock exchange.",
        "What is 2 + 2?",  # repeated again -- cached
        "Say hello.",
        "What is 2 + 2?",  # cached
    ]

    for i, q in enumerate(burst_questions, 1):
        result = qc.generate(q)
        status = "CACHED" if result["cached"] else ("ERROR" if result["error"] else "LIVE")
        print(f"[{i}] [{status}] {q!r} -> {result['error'] or (result['text'] or '').strip()[:100]}")