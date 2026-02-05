"""World memory management -- summarization for long-running campaigns.

As the world grows, raw state becomes too large for the LLM context window.
This module compresses old world data into summaries while retaining key facts.
"""

from __future__ import annotations

import logging

from app.llm.adapter import LLMAdapter, LLMConfig, LLMMessage
from app.models.turn import TurnRecord
from app.models.world import WorldState

logger = logging.getLogger(__name__)

SUMMARIZE_SYSTEM_PROMPT = """\
You are a concise summarizer for a D&D game's world state. Your job is to
compress verbose game history into key facts that the Dungeon Master needs
to maintain consistency.

RULES:
- Preserve ALL important facts: NPC names, locations, quest states, player achievements
- Preserve established relationships, alliances, and conflicts
- Remove redundant descriptions and blow-by-blow combat narration
- Keep the summary under 500 words
- Use bullet points for clarity
- Group information by category: Locations, NPCs, Quests, Key Events

Respond with ONLY the summary text, no JSON wrapping.
"""

TURN_SUMMARIZE_PROMPT = """\
You are summarizing a D&D game turn for future context. Condense the turn into
a single sentence capturing the most important outcome. Be factual and concise.

Respond with ONLY the summary sentence.
"""


class WorldMemoryManager:
    """Manages world memory compression for long campaigns."""

    def __init__(self, llm: LLMAdapter) -> None:
        self._llm = llm

    async def summarize_world(
        self,
        world: WorldState,
        recent_turns: list[TurnRecord],
        existing_summary: str = "",
    ) -> str:
        """Generate a compressed summary of the current world state.

        Called periodically (e.g. every 10 turns) to keep context manageable.
        """
        # Build raw state text
        locations_text = "\n".join(
            f"- {loc.name}: {loc.description[:100]}"
            f" (connections: {', '.join(loc.connections)})"
            for loc in world.locations.values()
        )

        lore_text = "\n".join(f"- {l}" for l in world.lore)

        quests_text = "\n".join(
            f"- {q.name}: {q.description} (status: {q.status})"
            for q in world.active_quests
        )

        turns_text = "\n".join(
            f"Turn {t.turn_number}: {t.dm_narrative[:200]}"
            for t in recent_turns
        )

        user_message = (
            f"EXISTING SUMMARY (update and compress this):\n"
            f"{existing_summary or '(none yet)'}\n\n"
            f"KNOWN LOCATIONS:\n{locations_text or '(none)'}\n\n"
            f"WORLD LORE:\n{lore_text or '(none)'}\n\n"
            f"ACTIVE QUESTS:\n{quests_text or '(none)'}\n\n"
            f"RECENT TURN NARRATIVES:\n{turns_text or '(none)'}\n\n"
            "Generate an updated, compressed summary."
        )

        messages = [LLMMessage(role="user", content=user_message)]
        response = await self._llm.send(
            system=SUMMARIZE_SYSTEM_PROMPT,
            messages=messages,
            config=LLMConfig(temperature=0.3, max_tokens=800),
        )

        return response.content.strip()

    async def summarize_turn(self, turn: TurnRecord) -> str:
        """Generate a one-line summary of a turn for history compression."""
        narrative_excerpt = turn.dm_narrative[:500] if turn.dm_narrative else ""
        actions_text = ", ".join(
            f"{a.player_id}: {a.action_text}" for a in turn.player_actions
        )
        rolls_text = ", ".join(
            f"{r.request.description}: {r.total}"
            for r in turn.dice_rolls
        )

        user_message = (
            f"TURN {turn.turn_number}:\n"
            f"Player actions: {actions_text or 'none'}\n"
            f"Dice rolls: {rolls_text or 'none'}\n"
            f"Narrative: {narrative_excerpt}\n\n"
            "Summarize this turn in one sentence."
        )

        messages = [LLMMessage(role="user", content=user_message)]
        response = await self._llm.send(
            system=TURN_SUMMARIZE_PROMPT,
            messages=messages,
            config=LLMConfig(temperature=0.2, max_tokens=100),
        )

        return response.content.strip()

    def estimate_token_count(self, text: str) -> int:
        """Rough estimate of token count (4 chars per token on average)."""
        return len(text) // 4

    def needs_compression(
        self,
        world: WorldState,
        recent_turns: list[TurnRecord],
        max_context_tokens: int = 6000,
    ) -> bool:
        """Check if the world state + history is approaching context limits."""
        world_text = world.to_prompt_summary()
        turns_text = "\n".join(t.dm_narrative for t in recent_turns)
        total = self.estimate_token_count(world_text + turns_text)
        return total > max_context_tokens
