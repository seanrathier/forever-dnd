/** Shared TypeScript types matching the backend Pydantic models. */

export interface AbilityScores {
  strength: number;
  dexterity: number;
  constitution: number;
  intelligence: number;
  wisdom: number;
  charisma: number;
}

export interface Item {
  id: string;
  name: string;
  description: string;
  item_type: string;
  properties: Record<string, unknown>;
  equipped: boolean;
}

export interface ActiveCondition {
  condition: string;
  duration_turns: number | null;
  source: string;
}

export interface SpellSlots {
  current: number;
  maximum: number;
}

export interface Character {
  id: string;
  name: string;
  race: string;
  character_class: string;
  level: number;
  ability_scores: AbilityScores;
  hp_current: number;
  hp_max: number;
  armor_class: number;
  speed: number;
  inventory: Item[];
  spell_slots: Record<number, SpellSlots>;
  conditions: ActiveCondition[];
  location_id: string;
  is_human_controlled: boolean;
  is_npc: boolean;
  personality_prompt: string | null;
  goals: string[];
  faction: string | null;
  disposition: string | null;
}

export interface GameConfig {
  max_players: number;
  turn_timeout_seconds: number;
  world_theme: string;
  difficulty: string;
}

export interface GameSession {
  id: string;
  name: string;
  status: string;
  current_turn: number;
  config: GameConfig;
  player_ids: string[];
  characters: Character[];
  world: WorldState;
  recent_narrative: string[];
}

export interface Location {
  id: string;
  name: string;
  description: string;
  connections: string[];
  npc_ids: string[];
  item_ids: string[];
  environment: Record<string, unknown>;
  visited: boolean;
}

export interface WorldState {
  locations: Record<string, Location>;
  lore: string[];
  active_quests: Quest[];
  active_encounter: Encounter | null;
  world_theme: string;
}

export interface Quest {
  id: string;
  name: string;
  description: string;
  status: string;
  objectives: string[];
  rewards: string[];
}

export interface Encounter {
  id: string;
  encounter_type: string;
  participant_ids: string[];
  initiative_order: string[];
  is_active: boolean;
  round_number: number;
}

export interface DiceRollResult {
  request: {
    roll_type: string;
    character_id: string;
    target_id: string | null;
    dice: string;
    modifier: number;
    advantage: boolean;
    disadvantage: boolean;
    dc: number | null;
    description: string;
  };
  individual_rolls: number[];
  natural_roll: number;
  total: number;
  success: boolean | null;
  is_critical_hit: boolean;
  is_critical_miss: boolean;
}

export interface TurnResult {
  turn: number;
  narrative: string;
  dice_rolls: DiceRollResult[];
  phase: string;
}

export interface PlayerAction {
  player_id: string;
  action_text: string;
}

export interface TurnHistoryEntry {
  turn: number;
  narrative: string;
  player_actions: PlayerAction[];
  dice_rolls: DiceRollResult[];
  summary: string;
}

export type TurnPhase =
  | "waiting_for_actions"
  | "collecting_actions"
  | "dm_processing"
  | "dice_resolution"
  | "dm_narration"
  | "npc_phase"
  | "complete";

export interface WebSocketEvent {
  type: string;
  [key: string]: unknown;
}

export interface SessionListItem {
  id: string;
  name: string;
  status: string;
  current_turn: number;
  player_count: number;
  max_players: number;
}
