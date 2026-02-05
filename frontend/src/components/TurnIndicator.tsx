"use client";

import type { TurnPhase } from "@/lib/types";

interface TurnIndicatorProps {
  phase: TurnPhase;
  turn: number;
}

const phaseLabels: Record<TurnPhase, string> = {
  waiting_for_actions: "Waiting",
  collecting_actions: "Submit Your Actions",
  dm_processing: "DM is Thinking...",
  dice_resolution: "Rolling Dice...",
  dm_narration: "DM is Narrating...",
  npc_phase: "NPCs are Acting...",
  complete: "Turn Complete",
};

const phaseColors: Record<TurnPhase, string> = {
  waiting_for_actions: "text-parchment-dark",
  collecting_actions: "text-gold",
  dm_processing: "text-parchment-dark",
  dice_resolution: "text-crimson-light",
  dm_narration: "text-parchment-dark",
  npc_phase: "text-parchment-dark",
  complete: "text-emerald",
};

export function TurnIndicator({ phase, turn }: TurnIndicatorProps) {
  const isActive = ["dm_processing", "dice_resolution", "dm_narration", "npc_phase"].includes(phase);

  return (
    <div className="flex items-center justify-between px-6 py-2 bg-shadow-light border-b border-shadow-medium shrink-0">
      <div className="flex items-center gap-3">
        <span className="font-[family-name:var(--font-display)] text-sm text-parchment-dark">
          Turn {turn}
        </span>
        <div className="w-px h-4 bg-shadow-medium" />
        <span className={`text-sm font-medium ${phaseColors[phase]}`}>
          {phaseLabels[phase]}
        </span>
      </div>
      {isActive && (
        <div className="flex gap-1">
          <div className="w-1.5 h-1.5 rounded-full bg-gold animate-bounce" style={{ animationDelay: "0ms" }} />
          <div className="w-1.5 h-1.5 rounded-full bg-gold animate-bounce" style={{ animationDelay: "150ms" }} />
          <div className="w-1.5 h-1.5 rounded-full bg-gold animate-bounce" style={{ animationDelay: "300ms" }} />
        </div>
      )}
    </div>
  );
}
