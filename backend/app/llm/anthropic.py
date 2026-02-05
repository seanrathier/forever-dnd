"""Anthropic Claude LLM provider."""

from __future__ import annotations

import os

from anthropic import AsyncAnthropic

from app.llm.adapter import LLMConfig, LLMMessage, LLMProvider, LLMResponse


class AnthropicProvider(LLMProvider):
    """Anthropic Claude provider implementation."""

    DEFAULT_MODEL = "claude-sonnet-4-20250514"

    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key or os.getenv("ANTHROPIC_API_KEY", "")
        self._client = AsyncAnthropic(api_key=self._api_key)

    async def send(
        self,
        system: str,
        messages: list[LLMMessage],
        config: LLMConfig | None = None,
    ) -> LLMResponse:
        cfg = config or LLMConfig()
        model = cfg.model or self.DEFAULT_MODEL

        anthropic_messages = [
            {"role": msg.role, "content": msg.content} for msg in messages
        ]

        response = await self._client.messages.create(
            model=model,
            max_tokens=cfg.max_tokens,
            temperature=cfg.temperature,
            system=system,
            messages=anthropic_messages,
        )

        content = ""
        for block in response.content:
            if block.type == "text":
                content += block.text

        return LLMResponse(
            content=content,
            model=response.model,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            },
            raw=response,
        )

    async def health_check(self) -> bool:
        try:
            await self._client.messages.create(
                model=self.DEFAULT_MODEL,
                max_tokens=10,
                messages=[{"role": "user", "content": "ping"}],
            )
            return True
        except Exception:
            return False
