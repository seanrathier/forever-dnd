"""FastAPI application entry point."""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes
from app.api.auth_routes import auth_router
from app.agents.dm_agent import DMAgent
from app.agents.npc_agent import NPCAgent
from app.core.auth import AuthManager
from app.core.state_manager import StateManager
from app.core.turn_manager import TurnManager
from app.core.world_memory import WorldMemoryManager
from app.db.database import init_db
from app.llm.adapter import LLMAdapter, LLMConfig

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Global instances
llm_adapter = LLMAdapter()
state_manager = StateManager()
auth_manager = AuthManager()
dm_agent: DMAgent | None = None
npc_agent: NPCAgent | None = None
memory_manager: WorldMemoryManager | None = None


def setup_llm_providers() -> None:
    """Register available LLM providers based on environment variables."""
    global dm_agent, npc_agent, memory_manager

    anthropic_key = os.getenv("ANTHROPIC_API_KEY", "")
    openai_key = os.getenv("OPENAI_API_KEY", "")

    if anthropic_key and anthropic_key != "your-anthropic-key-here":
        from app.llm.anthropic import AnthropicProvider

        llm_adapter.register_provider("anthropic", AnthropicProvider(anthropic_key), default=True)
        logger.info("Registered Anthropic provider")

    if openai_key and openai_key != "your-openai-key-here":
        from app.llm.openai_provider import OpenAIProvider

        llm_adapter.register_provider(
            "openai", OpenAIProvider(openai_key), default=not anthropic_key
        )
        logger.info("Registered OpenAI provider")

    if not llm_adapter._providers:
        logger.warning(
            "No LLM providers configured! Set ANTHROPIC_API_KEY or OPENAI_API_KEY."
        )

    # Configure agent-specific model settings
    if llm_adapter._default_provider:
        llm_adapter.configure_agent(
            "dm", llm_adapter._default_provider, LLMConfig(temperature=0.8, max_tokens=3000)
        )
        llm_adapter.configure_agent(
            "npc", llm_adapter._default_provider, LLMConfig(temperature=0.9, max_tokens=1000)
        )
        llm_adapter.configure_agent(
            "player_agent", llm_adapter._default_provider, LLMConfig(temperature=0.7, max_tokens=500)
        )

    dm_agent = DMAgent(llm_adapter)
    npc_agent = NPCAgent(llm_adapter)
    memory_manager = WorldMemoryManager(llm_adapter)


async def create_turn_manager(session_id: str) -> TurnManager:
    """Create a turn manager for a game session."""
    if dm_agent is None:
        raise RuntimeError("DM agent not initialized. Check LLM provider configuration.")
    return TurnManager(
        session_id=session_id,
        state=state_manager,
        dm_agent=dm_agent,
        npc_agent=npc_agent,
        memory_manager=memory_manager,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    logger.info("Starting Forever DnD server...")
    await init_db()
    setup_llm_providers()

    # Share state with routes
    routes.state_manager = state_manager

    logger.info("Server ready!")
    yield
    logger.info("Shutting down...")


app = FastAPI(
    title="Forever DnD",
    description="A D&D-style game powered by LLM agents",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes.router, prefix="/api")
app.include_router(auth_router, prefix="/api/auth")


@app.get("/")
async def root():
    return {
        "name": "Forever DnD",
        "version": "0.1.0",
        "status": "running",
    }


@app.get("/health")
async def health():
    providers = list(llm_adapter._providers.keys())
    return {
        "status": "healthy",
        "llm_providers": providers,
        "default_provider": llm_adapter._default_provider,
    }
