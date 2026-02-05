"use client";

import { useCallback, useEffect, useState } from "react";
import * as api from "@/lib/api";
import type {
  Character,
  DiceRollResult,
  GameSession,
  TurnHistoryEntry,
  TurnPhase,
  WebSocketEvent,
} from "@/lib/types";

interface GameState {
  session: GameSession | null;
  characters: Character[];
  turnPhase: TurnPhase;
  currentTurn: number;
  narrative: string[];
  diceRolls: DiceRollResult[];
  history: TurnHistoryEntry[];
  loading: boolean;
  error: string | null;
}

export function useGameState(sessionId: string) {
  const [state, setState] = useState<GameState>({
    session: null,
    characters: [],
    turnPhase: "waiting_for_actions",
    currentTurn: 0,
    narrative: [],
    diceRolls: [],
    history: [],
    loading: true,
    error: null,
  });

  const loadSession = useCallback(async () => {
    try {
      setState((s) => ({ ...s, loading: true, error: null }));
      const session = await api.getSession(sessionId);
      const history = await api.getHistory(sessionId);
      setState((s) => ({
        ...s,
        session,
        characters: session.characters,
        currentTurn: session.current_turn,
        narrative: session.recent_narrative || [],
        history,
        loading: false,
      }));
    } catch (err) {
      setState((s) => ({
        ...s,
        loading: false,
        error: err instanceof Error ? err.message : "Failed to load session",
      }));
    }
  }, [sessionId]);

  useEffect(() => {
    loadSession();
  }, [loadSession]);

  const handleWebSocketEvent = useCallback((event: WebSocketEvent) => {
    switch (event.type) {
      case "game_started":
        setState((s) => ({
          ...s,
          narrative: [...s.narrative, event.narrative as string],
          currentTurn: event.turn as number,
        }));
        break;

      case "turn_started":
        setState((s) => ({
          ...s,
          turnPhase: "collecting_actions" as TurnPhase,
          currentTurn: event.turn as number,
          diceRolls: [],
        }));
        break;

      case "phase_change":
        setState((s) => ({
          ...s,
          turnPhase: event.phase as TurnPhase,
        }));
        break;

      case "dice_rolled":
        setState((s) => ({
          ...s,
          diceRolls: event.rolls as DiceRollResult[],
        }));
        break;

      case "turn_complete":
        setState((s) => ({
          ...s,
          turnPhase: "complete" as TurnPhase,
          narrative: [...s.narrative, event.narrative as string],
          diceRolls: (event.dice_rolls as DiceRollResult[]) || [],
        }));
        // Reload session to get updated state
        loadSession();
        break;

      case "action_submitted":
        // Could show a notification
        break;
    }
  }, [loadSession]);

  const startGame = useCallback(async () => {
    try {
      setState((s) => ({ ...s, loading: true, error: null }));
      const result = await api.startGame(sessionId);
      setState((s) => ({
        ...s,
        narrative: [...s.narrative, result.narrative],
        currentTurn: result.turn,
        loading: false,
      }));
    } catch (err) {
      setState((s) => ({
        ...s,
        loading: false,
        error: err instanceof Error ? err.message : "Failed to start game",
      }));
    }
  }, [sessionId]);

  const beginTurn = useCallback(async () => {
    try {
      const result = await api.beginTurn(sessionId);
      setState((s) => ({
        ...s,
        turnPhase: result.phase as TurnPhase,
        currentTurn: result.turn,
      }));
    } catch (err) {
      setState((s) => ({
        ...s,
        error: err instanceof Error ? err.message : "Failed to begin turn",
      }));
    }
  }, [sessionId]);

  const submitAction = useCallback(
    async (playerId: string, actionText: string) => {
      try {
        await api.submitAction(sessionId, playerId, actionText);
      } catch (err) {
        setState((s) => ({
          ...s,
          error: err instanceof Error ? err.message : "Failed to submit action",
        }));
      }
    },
    [sessionId]
  );

  const processTurn = useCallback(async () => {
    try {
      setState((s) => ({ ...s, loading: true }));
      const result = await api.processTurn(sessionId);
      setState((s) => ({
        ...s,
        narrative: [...s.narrative, result.narrative],
        diceRolls: result.dice_rolls,
        turnPhase: result.phase as TurnPhase,
        loading: false,
      }));
      loadSession();
    } catch (err) {
      setState((s) => ({
        ...s,
        loading: false,
        error: err instanceof Error ? err.message : "Failed to process turn",
      }));
    }
  }, [sessionId, loadSession]);

  return {
    ...state,
    handleWebSocketEvent,
    startGame,
    beginTurn,
    submitAction,
    processTurn,
    reload: loadSession,
  };
}
