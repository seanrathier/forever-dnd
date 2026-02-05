"use client";

import { useState } from "react";
import type { TurnPhase } from "@/lib/types";

interface ActionBarProps {
  sessionId: string;
  playerId: string;
  phase: TurnPhase;
  onSubmit: (playerId: string, actionText: string) => Promise<void>;
  onBeginTurn: () => Promise<void>;
  onProcessTurn: () => Promise<void>;
}

const quickActions = [
  { label: "Attack", template: "I attack the nearest enemy with my weapon" },
  { label: "Cast Spell", template: "I cast " },
  { label: "Defend", template: "I take the Dodge action, focusing on defense" },
  { label: "Move", template: "I move toward " },
  { label: "Talk", template: 'I say to ' },
  { label: "Search", template: "I search the area for " },
  { label: "Use Item", template: "I use my " },
  { label: "Hide", template: "I attempt to hide" },
];

export function ActionBar({
  sessionId,
  playerId,
  phase,
  onSubmit,
  onBeginTurn,
  onProcessTurn,
}: ActionBarProps) {
  const [actionText, setActionText] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  const canSubmit = phase === "collecting_actions" && !submitted;
  const isProcessing = ["dm_processing", "dice_resolution", "dm_narration", "npc_phase"].includes(phase);

  const handleSubmit = async () => {
    if (!actionText.trim() || !playerId) return;
    setSubmitting(true);
    try {
      await onSubmit(playerId, actionText.trim());
      setActionText("");
      setSubmitted(true);
    } finally {
      setSubmitting(false);
    }
  };

  const handleQuickAction = (template: string) => {
    setActionText(template);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey && canSubmit) {
      e.preventDefault();
      handleSubmit();
    }
  };

  // Reset submitted state when a new turn starts
  if (phase === "collecting_actions" && submitted) {
    // Already submitted this turn
  }
  if (phase === "complete" || phase === "waiting_for_actions") {
    if (submitted) setSubmitted(false);
  }

  return (
    <div className="border-t border-shadow-medium bg-shadow-light p-4 shrink-0">
      {/* Quick action buttons */}
      <div className="flex flex-wrap gap-2 mb-3">
        {quickActions.map((qa) => (
          <button
            key={qa.label}
            onClick={() => handleQuickAction(qa.template)}
            disabled={!canSubmit}
            className="px-3 py-1 text-xs rounded border border-shadow-medium
                       text-parchment-dark hover:text-parchment hover:border-gold-dim
                       disabled:opacity-30 disabled:hover:border-shadow-medium
                       transition-colors"
          >
            {qa.label}
          </button>
        ))}
      </div>

      {/* Action input */}
      <div className="flex gap-3">
        <input
          type="text"
          value={actionText}
          onChange={(e) => setActionText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={
            canSubmit
              ? "What do you do? (e.g. 'I attack the goblin with my sword')"
              : isProcessing
                ? "The Dungeon Master is processing..."
                : submitted
                  ? "Action submitted! Waiting for other players..."
                  : "Waiting for next turn..."
          }
          disabled={!canSubmit}
          className="flex-1 bg-shadow border border-shadow-medium rounded-lg px-4 py-2
                     text-parchment placeholder-ink-light
                     focus:outline-none focus:border-gold-dim
                     disabled:opacity-50 transition-colors"
        />

        {canSubmit && (
          <button
            onClick={handleSubmit}
            disabled={!actionText.trim() || submitting}
            className="px-6 py-2 bg-crimson hover:bg-crimson-light disabled:opacity-50
                       text-parchment rounded-lg font-[family-name:var(--font-display)]
                       tracking-wider transition-colors"
          >
            {submitting ? "..." : "Act"}
          </button>
        )}

        {/* Turn control buttons (for DM/host) */}
        {(phase === "complete" || phase === "waiting_for_actions") && (
          <button
            onClick={async () => {
              await onBeginTurn();
              setSubmitted(false);
            }}
            className="px-4 py-2 bg-emerald hover:bg-emerald/80 text-parchment rounded-lg
                       font-[family-name:var(--font-display)] text-sm tracking-wider transition-colors"
          >
            Next Turn
          </button>
        )}

        {phase === "collecting_actions" && submitted && (
          <button
            onClick={onProcessTurn}
            className="px-4 py-2 bg-gold-dim hover:bg-gold text-shadow rounded-lg
                       font-[family-name:var(--font-display)] text-sm tracking-wider transition-colors"
          >
            Process
          </button>
        )}
      </div>
    </div>
  );
}
