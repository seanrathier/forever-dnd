/** API client for the Forever DnD backend. */

import type {
  Character,
  GameSession,
  SessionListItem,
  TurnHistoryEntry,
  TurnResult,
} from "./types";

const API_BASE = "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || `API error: ${res.status}`);
  }
  return res.json();
}

// ---- Sessions ----

export async function createSession(data: {
  name: string;
  world_theme?: string;
  max_players?: number;
  turn_timeout_seconds?: number;
}): Promise<SessionListItem> {
  return request("/sessions", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function listSessions(): Promise<SessionListItem[]> {
  return request("/sessions");
}

export async function getSession(sessionId: string): Promise<GameSession> {
  return request(`/sessions/${sessionId}`);
}

// ---- Characters ----

export async function createCharacter(
  sessionId: string,
  data: {
    name: string;
    race?: string;
    character_class?: string;
    level?: number;
    strength?: number;
    dexterity?: number;
    constitution?: number;
    intelligence?: number;
    wisdom?: number;
    charisma?: number;
    is_human_controlled?: boolean;
  }
): Promise<Character> {
  return request(`/sessions/${sessionId}/characters`, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function listCharacters(sessionId: string): Promise<Character[]> {
  return request(`/sessions/${sessionId}/characters`);
}

// ---- Game Flow ----

export async function startGame(
  sessionId: string
): Promise<{ status: string; narrative: string; turn: number }> {
  return request(`/sessions/${sessionId}/start`, { method: "POST" });
}

export async function beginTurn(
  sessionId: string
): Promise<{ turn: number; phase: string }> {
  return request(`/sessions/${sessionId}/turns/begin`, { method: "POST" });
}

export async function submitAction(
  sessionId: string,
  playerId: string,
  actionText: string
): Promise<{ status: string; action_count: number }> {
  return request(`/sessions/${sessionId}/turns/action`, {
    method: "POST",
    body: JSON.stringify({ player_id: playerId, action_text: actionText }),
  });
}

export async function processTurn(sessionId: string): Promise<TurnResult> {
  return request(`/sessions/${sessionId}/turns/process`, { method: "POST" });
}

export async function getTurnStatus(
  sessionId: string
): Promise<{ phase: string; turn: number | null; actions_submitted: number; narrative: string | null }> {
  return request(`/sessions/${sessionId}/turns/status`);
}

export async function getHistory(
  sessionId: string,
  count = 10
): Promise<TurnHistoryEntry[]> {
  return request(`/sessions/${sessionId}/history?count=${count}`);
}
