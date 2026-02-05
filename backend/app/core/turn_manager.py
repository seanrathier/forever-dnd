"""Turn manager -- orchestrates the turn cycle."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from app.agents.dm_agent import DMAgent
from app.agents.npc_agent import NPCAgent
from app.core.dice_engine import resolve_roll
from app.core.state_manager import StateManager
from app.core.world_memory import WorldMemoryManager
from app.models.turn import (
    DMResponse,
    DiceRollResult,
    NPCAction,
    PlayerAction,
    TurnPhase,
    TurnRecord,
)
from app.models.world import WorldState

logger = logging.getLogger(__name__)


class TurnManager:
    """Coordinates the turn cycle for a game session."""

    def __init__(
        self,
        session_id: str,
        state: StateManager,
        dm_agent: DMAgent,
        npc_agent: NPCAgent | None = None,
        memory_manager: WorldMemoryManager | None = None,
    ) -> None:
        self.session_id = session_id
        self._state = state
        self._dm = dm_agent
        self._npc_agent = npc_agent
        self._memory = memory_manager
        self._world_summary: str = ""
        self._current_turn: TurnRecord | None = None
        self._collected_actions: dict[str, PlayerAction] = {}
        self._phase = TurnPhase.WAITING
        self._action_event = asyncio.Event()
        self._listeners: list[asyncio.Queue] = []

    @property
    def phase(self) -> TurnPhase:
        return self._phase

    @property
    def current_turn(self) -> TurnRecord | None:
        return self._current_turn

    @property
    def collected_action_count(self) -> int:
        return len(self._collected_actions)

    def subscribe(self) -> asyncio.Queue:
        """Subscribe to turn events. Returns a queue that receives updates."""
        q: asyncio.Queue = asyncio.Queue()
        self._listeners.append(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        if q in self._listeners:
            self._listeners.remove(q)

    async def _broadcast(self, event: dict) -> None:
        """Send an event to all subscribers."""
        for q in self._listeners:
            await q.put(event)

    async def start_game(self) -> str:
        """Start the game and generate the opening scene."""
        game = await self._state.get_session(self.session_id)
        if not game:
            raise ValueError(f"Session {self.session_id} not found")

        game.status = "active"
        game.current_turn = 0
        await self._state.update_session(game)

        # Generate opening scene
        characters = await self._state.get_characters(self.session_id)
        world = await self._state.get_world(self.session_id)

        dm_response = await self._dm.generate_opening_scene(
            characters=characters,
            world=world,
            game_theme=game.config.world_theme,
        )

        # Apply state mutations from the opening
        await self._state.apply_mutations(self.session_id, dm_response.state_mutations)

        # Save as turn 0
        turn = TurnRecord(
            turn_number=0,
            phase=TurnPhase.COMPLETE,
            dm_narrative=dm_response.narrative,
            state_mutations=dm_response.state_mutations,
            summary=f"Adventure begins: {dm_response.narrative[:100]}...",
        )
        turn.completed_at = datetime.now(timezone.utc)
        await self._state.save_turn(self.session_id, turn)

        game.dm_narrative_history.append(dm_response.narrative)
        await self._state.update_session(game)

        await self._broadcast({
            "type": "game_started",
            "narrative": dm_response.narrative,
            "turn": 0,
        })

        return dm_response.narrative

    async def begin_turn(self) -> int:
        """Start a new turn and begin collecting player actions."""
        game = await self._state.get_session(self.session_id)
        if not game:
            raise ValueError(f"Session {self.session_id} not found")

        game.current_turn += 1
        await self._state.update_session(game)

        self._current_turn = TurnRecord(turn_number=game.current_turn)
        self._collected_actions.clear()
        self._phase = TurnPhase.COLLECTING
        self._action_event.clear()

        await self._broadcast({
            "type": "turn_started",
            "turn": game.current_turn,
            "phase": self._phase.value,
        })

        return game.current_turn

    async def submit_action(self, player_id: str, action_text: str) -> bool:
        """Submit a player action for the current turn."""
        if self._phase != TurnPhase.COLLECTING:
            return False

        action = PlayerAction(player_id=player_id, action_text=action_text)
        self._collected_actions[player_id] = action

        await self._broadcast({
            "type": "action_submitted",
            "player_id": player_id,
            "count": len(self._collected_actions),
        })

        # Check if all players have submitted
        game = await self._state.get_session(self.session_id)
        if game and len(self._collected_actions) >= len(game.player_ids):
            self._action_event.set()

        return True

    async def wait_for_actions(self, timeout: float | None = None) -> list[PlayerAction]:
        """Wait for all players to submit or timeout."""
        game = await self._state.get_session(self.session_id)
        effective_timeout = timeout
        if effective_timeout is None and game:
            effective_timeout = game.config.turn_timeout_seconds

        try:
            await asyncio.wait_for(
                self._action_event.wait(),
                timeout=effective_timeout,
            )
        except asyncio.TimeoutError:
            logger.info(
                f"Turn {self._current_turn.turn_number if self._current_turn else '?'}: "
                f"action timeout, proceeding with {len(self._collected_actions)} actions"
            )

        return list(self._collected_actions.values())

    async def process_turn(self, actions: list[PlayerAction] | None = None) -> TurnRecord:
        """Process the current turn: DM evaluation, dice rolls, narration."""
        if not self._current_turn:
            raise ValueError("No active turn. Call begin_turn() first.")

        if actions is None:
            actions = list(self._collected_actions.values())

        self._current_turn.player_actions = actions
        self._phase = TurnPhase.DM_PROCESSING
        await self._broadcast({"type": "phase_change", "phase": self._phase.value})

        # Gather state
        characters = await self._state.get_characters(self.session_id)
        world = await self._state.get_world(self.session_id)
        recent_turns = await self._state.get_recent_turns(self.session_id, 3)
        game = await self._state.get_session(self.session_id)
        theme = game.config.world_theme if game else "classic fantasy"

        # Step 1: DM processes actions (may request dice rolls)
        dm_response = await self._dm.process_turn(
            player_actions=actions,
            characters=characters,
            world=world,
            recent_turns=recent_turns,
            game_theme=theme,
        )

        # Step 2: Resolve dice rolls if any
        dice_results: list[DiceRollResult] = []
        if dm_response.dice_requests:
            self._phase = TurnPhase.DICE_RESOLUTION
            await self._broadcast({"type": "phase_change", "phase": self._phase.value})

            for req in dm_response.dice_requests:
                result = resolve_roll(req)
                dice_results.append(result)

            self._current_turn.dice_rolls = dice_results
            await self._broadcast({
                "type": "dice_rolled",
                "rolls": [r.model_dump(mode="json") for r in dice_results],
            })

            # Step 3: DM narrates the results
            self._phase = TurnPhase.DM_NARRATION
            await self._broadcast({"type": "phase_change", "phase": self._phase.value})

            dm_response = await self._dm.narrate_with_rolls(
                original_actions=actions,
                dice_results=dice_results,
                characters=characters,
                world=world,
                game_theme=theme,
            )

        # Apply state mutations
        if dm_response.state_mutations:
            changes = await self._state.apply_mutations(
                self.session_id, dm_response.state_mutations
            )
            logger.info(f"Applied {len(changes)} state mutations: {changes}")

        # Step 4: NPC phase
        npc_actions: list[NPCAction] = []
        if self._npc_agent:
            npc_actions = await self._run_npc_phase(
                dm_response.narrative, characters, world
            )
            self._current_turn.npc_actions = npc_actions

        # Finalize turn record
        self._current_turn.dm_narrative = dm_response.narrative
        self._current_turn.state_mutations = dm_response.state_mutations
        self._current_turn.summary = dm_response.narrative[:150]
        self._current_turn.phase = TurnPhase.COMPLETE
        self._current_turn.completed_at = datetime.now(timezone.utc)
        self._phase = TurnPhase.COMPLETE

        await self._state.save_turn(self.session_id, self._current_turn)

        # Summarize turn for compressed history
        if self._memory and self._current_turn.summary == dm_response.narrative[:150]:
            try:
                summary = await self._memory.summarize_turn(self._current_turn)
                self._current_turn.summary = summary
            except Exception as e:
                logger.warning(f"Turn summarization failed: {e}")

        # Check if world memory needs compression
        if self._memory:
            all_turns = await self._state.get_recent_turns(self.session_id, 20)
            if self._memory.needs_compression(world, all_turns):
                try:
                    self._world_summary = await self._memory.summarize_world(
                        world, all_turns, self._world_summary
                    )
                    logger.info("World memory compressed successfully")
                except Exception as e:
                    logger.warning(f"World memory compression failed: {e}")

        # Update game session narrative history
        if game:
            game.dm_narrative_history.append(dm_response.narrative)
            # Keep only last 10 narratives in memory
            if len(game.dm_narrative_history) > 10:
                game.dm_narrative_history = game.dm_narrative_history[-10:]
            await self._state.update_session(game)

        await self._broadcast({
            "type": "turn_complete",
            "turn": self._current_turn.turn_number,
            "narrative": dm_response.narrative,
            "dice_rolls": [r.model_dump(mode="json") for r in dice_results],
            "npc_actions": [a.model_dump(mode="json") for a in npc_actions],
        })

        return self._current_turn

    async def _run_npc_phase(
        self,
        scene_narrative: str,
        characters: list,
        world: WorldState,
    ) -> list[NPCAction]:
        """Run the NPC decision phase."""
        if not self._npc_agent:
            return []

        self._phase = TurnPhase.NPC_PHASE
        await self._broadcast({"type": "phase_change", "phase": self._phase.value})

        npcs = [c for c in characters if c.is_npc and c.is_alive]
        if not npcs:
            return []

        players = [c for c in characters if not c.is_npc]
        all_actions: list[NPCAction] = []

        # Major NPCs get individual calls; minor NPCs grouped
        major_npcs = [n for n in npcs if n.personality_prompt]
        minor_npcs = [n for n in npcs if not n.personality_prompt]

        # Process major NPCs individually
        for npc in major_npcs:
            try:
                action = await self._npc_agent.decide_action(
                    npc=npc,
                    visible_scene=scene_narrative,
                    recent_events=scene_narrative[:200],
                    nearby_characters=players,
                )
                all_actions.append(action)
            except Exception as e:
                logger.warning(f"NPC {npc.name} decision failed: {e}")
                all_actions.append(NPCAction(
                    npc_id=npc.id, action_text="stands watchfully"
                ))

        # Process minor NPCs as a group
        if minor_npcs:
            try:
                group_actions = await self._npc_agent.decide_group_actions(
                    npcs=minor_npcs,
                    visible_scene=scene_narrative,
                    recent_events=scene_narrative[:200],
                    nearby_characters=players,
                )
                all_actions.extend(group_actions)
            except Exception as e:
                logger.warning(f"Group NPC decision failed: {e}")
                for npc in minor_npcs:
                    all_actions.append(NPCAction(
                        npc_id=npc.id, action_text="remains in place"
                    ))

        await self._broadcast({
            "type": "npc_actions",
            "actions": [a.model_dump(mode="json") for a in all_actions],
        })

        return all_actions

    async def run_full_turn(self, timeout: float | None = None) -> TurnRecord:
        """Convenience: begin turn, wait for actions, process, and return result."""
        await self.begin_turn()
        actions = await self.wait_for_actions(timeout)
        return await self.process_turn(actions)
