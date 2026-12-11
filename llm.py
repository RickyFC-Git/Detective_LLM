"""Cliente LLM minimalista.

Usa a API compatível com OpenAI, que funciona com:
  - Ollama local      -> base_url="http://localhost:11434/v1", api_key="ollama"
  - Outros fornecedores com endpoint compatível (basta mudar base_url/api_key)
  - OpenAI            -> base_url omitido

O modelo especial "mock" responde com uma letra aleatória (para testar o pipeline
sem gastar tokens e como baseline de acaso).
"""
import os
import random
import time
from dotenv import load_dotenv
load_dotenv()

class LLM:
    def __init__(self, model, base_url=None, api_key=None, temperature=0.0,
                 max_tokens=4000, max_retries=3):
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.max_retries = max_retries
        self.client = None
        if model != "mock":
            from openai import OpenAI  # import tardio: o modo mock não precisa do pacote
            self.client = OpenAI(
                base_url=base_url or os.environ.get("LLM_BASE_URL"),
                api_key=api_key or os.environ.get("LLM_API_KEY", "none"),
            )

    def ask(self, prompt, system=None):
        if self.model == "mock":
            return f"Final answer: {random.choice('ABCD')}"

        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        for attempt in range(self.max_retries):
            try:
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                )
                return resp.choices[0].message.content or ""
            except Exception as e:  # limites de taxa, falhas de rede, etc.
                wait = 2 ** attempt * 2
                print(f"[aviso] erro na chamada ({e}); a tentar de novo em {wait}s")
                time.sleep(wait)
        return ""
