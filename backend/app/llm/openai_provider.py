"""OpenAI GPT LLM provider."""

from __future__ import annotations

import os

from openai import AsyncOpenAI

from app.llm.adapter import LLMConfig, LLMMessage, LLMProvider, LLMResponse


class OpenAIProvider(LLMProvider):
    """OpenAI GPT provider implementation."""

    DEFAULT_MODEL = "gpt-4o"

    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key or os.getenv("OPENAI_API_KEY", "")
        self._client = AsyncOpenAI(api_key=self._api_key)

    async def send(
        self,
        system: str,
        messages: list[LLMMessage],
        config: LLMConfig | None = None,
    ) -> LLMResponse:
        cfg = config or LLMConfig()
        model = cfg.model or self.DEFAULT_MODEL

        openai_messages: list[dict[str, str]] = [
            {"role": "system", "content": system}
        ]
        openai_messages.extend(
            {"role": msg.role, "content": msg.content} for msg in messages
        )

        response = await self._client.chat.completions.create(
            model=model,
            max_tokens=cfg.max_tokens,
            temperature=cfg.temperature,
            messages=openai_messages,  # type: ignore[arg-type]
        )

        content = response.choices[0].message.content or ""
        usage = {}
        if response.usage:
            usage = {
                "input_tokens": response.usage.prompt_tokens,
                "output_tokens": response.usage.completion_tokens,
            }

        return LLMResponse(
            content=content,
            model=response.model or model,
            usage=usage,
            raw=response,
        )

    async def health_check(self) -> bool:
        try:
            await self._client.chat.completions.create(
                model=self.DEFAULT_MODEL,
                max_tokens=10,
                messages=[{"role": "user", "content": "ping"}],
            )
            return True
        except Exception:
            return False
