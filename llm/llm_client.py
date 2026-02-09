import time
import google.generativeai as genai


class LLMClient:
    def __init__(self, api_key: str = None, min_interval_seconds: float = 15.0):
        self.api_key = api_key
        self.model = None
        self.min_interval = float(min_interval_seconds)
        self._last_call = 0.0

        if not self.api_key:
            print("ERROR: api key not found")
        try:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel("gemini-2.5-flash")
        except Exception:
            print("Failed to initialize LLM client.")

    def generate(self, user="") -> str:
        if not self.model:
            print("LLM model is not initialized.")
            return None

        now = time.time()
        elapsed = now - self._last_call
        if elapsed < self.min_interval:
            wait = self.min_interval - elapsed
            print(f"Rate limit: sleeping {wait:.1f}s before making request")
            time.sleep(wait)

        try:
            message = self.model.generate_content(
                f"{user}",
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=8192,
                    temperature=0.7,
                )
            )
            self._last_call = time.time()
            print("use llm")
            return message.text
        except Exception as e:
            self._last_call = time.time()
            print(e)
            return None
        
