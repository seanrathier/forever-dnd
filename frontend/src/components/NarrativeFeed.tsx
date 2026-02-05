"use client";

import { useEffect, useRef } from "react";
import type { TurnHistoryEntry } from "@/lib/types";

interface NarrativeFeedProps {
  narratives: string[];
  history: TurnHistoryEntry[];
}

export function NarrativeFeed({ narratives, history }: NarrativeFeedProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [narratives]);

  // Combine history entries and live narratives
  const entries: { key: string; text: string; turn?: number; actions?: { player_id: string; action_text: string }[] }[] = [];

  for (const h of history) {
    entries.push({
      key: `history-${h.turn}`,
      text: h.narrative,
      turn: h.turn,
      actions: h.player_actions,
    });
  }

  // Add any narratives not in history
  const historyNarratives = new Set(history.map((h) => h.narrative));
  for (let i = 0; i < narratives.length; i++) {
    if (!historyNarratives.has(narratives[i])) {
      entries.push({
        key: `live-${i}`,
        text: narratives[i],
      });
    }
  }

  return (
    <div className="flex-1 overflow-y-auto px-6 py-4 space-y-6">
      {entries.length === 0 && (
        <p className="text-center text-parchment-dark italic py-12">
          The adventure awaits...
        </p>
      )}

      {entries.map((entry) => (
        <div key={entry.key} className="animate-fade-in-up">
          {/* Turn header */}
          {entry.turn !== undefined && (
            <div className="flex items-center gap-3 mb-2">
              <div className="h-px flex-1 bg-shadow-medium" />
              <span className="text-xs text-gold-dim font-[family-name:var(--font-display)] tracking-wider">
                Turn {entry.turn}
              </span>
              <div className="h-px flex-1 bg-shadow-medium" />
            </div>
          )}

          {/* Player actions */}
          {entry.actions && entry.actions.length > 0 && (
            <div className="mb-3 space-y-1">
              {entry.actions.map((a, i) => (
                <p
                  key={i}
                  className="text-sm text-parchment-dark italic pl-4 border-l-2 border-gold-dim"
                >
                  <span className="text-gold-dim font-semibold">
                    {a.player_id}
                  </span>
                  : &quot;{a.action_text}&quot;
                </p>
              ))}
            </div>
          )}

          {/* DM narrative */}
          <div className="prose prose-invert max-w-none">
            {entry.text.split("\n").map((paragraph, i) => (
              <p
                key={i}
                className="text-parchment leading-relaxed mb-2"
              >
                {paragraph}
              </p>
            ))}
          </div>
        </div>
      ))}

      <div ref={bottomRef} />
    </div>
  );
}
