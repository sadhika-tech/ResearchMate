"""
Generation step: combines retrieved context with the user's question
and calls Gemini via the google-genai SDK (supports both AIza and AQ
format API keys, unlike the older google-generativeai library).
"""

from google import genai
from google.genai import types

from app.rag.prompts import SYSTEM_PROMPT


class Generator:
    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash"):
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name

    def _build_context_block(self, retrieved_chunks: list[dict]) -> str:
        blocks = []
        for chunk in retrieved_chunks:
            meta = chunk["metadata"]
            blocks.append(
                f"[Source: {meta.get('source')} | Page: {meta.get('page')}]\n{chunk['text']}"
            )
        return "\n\n---\n\n".join(blocks)

    def generate(self, question: str, retrieved_chunks: list[dict]) -> str:
        if not retrieved_chunks:
            return (
                "I couldn't find any relevant information in the uploaded "
                "documents to answer that question."
            )

        context = self._build_context_block(retrieved_chunks)
        prompt = f"CONTEXT:\n{context}\n\nQUESTION:\n{question}"

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
            ),
        )
        return response.text