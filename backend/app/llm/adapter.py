"""LLM provider adapter -- abstraction layer for multiple LLM providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class LLMMessage:
    role: str  # "user", "assistant"
    content: str


@dataclass
class LLMConfig:
    model: str = ""
    temperature: float = 0.7
    max_tokens: int = 2048
    stop_sequences: list[str] = field(default_factory=list)


@dataclass
class LLMResponse:
    content: str
    model: str = ""
    usage: dict[str, int] = field(default_factory=dict)
    raw: Any = None


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def send(
        self,
        system: str,
        messages: list[LLMMessage],
        config: LLMConfig | None = None,
    ) -> LLMResponse:
        """Send a prompt to the LLM and return the response."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the provider is available."""
        ...


class LLMAdapter:
    """Manages multiple LLM providers with fallback support."""

    def __init__(self) -> None:
        self._providers: dict[str, LLMProvider] = {}
        self._default_provider: str = ""
        self._agent_configs: dict[str, tuple[str, LLMConfig]] = {}

    def register_provider(
        self, name: str, provider: LLMProvider, default: bool = False
    ) -> None:
        """Register an LLM provider."""
        self._providers[name] = provider
        if default or not self._default_provider:
            self._default_provider = name

    def configure_agent(
        self, agent_name: str, provider_name: str, config: LLMConfig
    ) -> None:
        """Configure which provider and settings an agent should use."""
        self._agent_configs[agent_name] = (provider_name, config)

    def get_provider(self, name: str | None = None) -> LLMProvider:
        """Get a provider by name, or the default."""
        provider_name = name or self._default_provider
        if provider_name not in self._providers:
            raise ValueError(
                f"Provider '{provider_name}' not registered. "
                f"Available: {list(self._providers.keys())}"
            )
        return self._providers[provider_name]

    def get_agent_config(self, agent_name: str) -> tuple[LLMProvider, LLMConfig]:
        """Get the configured provider and config for an agent."""
        if agent_name in self._agent_configs:
            provider_name, config = self._agent_configs[agent_name]
            return self.get_provider(provider_name), config
        return self.get_provider(), LLMConfig()

    async def send(
        self,
        system: str,
        messages: list[LLMMessage],
        agent_name: str | None = None,
        config: LLMConfig | None = None,
    ) -> LLMResponse:
        """Send a prompt using the agent's configured provider, with fallback."""
        if agent_name:
            provider, agent_config = self.get_agent_config(agent_name)
            effective_config = config or agent_config
        else:
            provider = self.get_provider()
            effective_config = config or LLMConfig()

        try:
            return await provider.send(system, messages, effective_config)
        except Exception as primary_err:
            # Try fallback providers
            for name, fallback in self._providers.items():
                if fallback is not provider:
                    try:
                        return await fallback.send(system, messages, effective_config)
                    except Exception:
                        continue
            raise primary_err
