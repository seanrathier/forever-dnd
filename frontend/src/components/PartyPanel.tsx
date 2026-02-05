"use client";

import type { Character } from "@/lib/types";

interface PartyPanelProps {
  characters: Character[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}

export function PartyPanel({ characters, selectedId, onSelect }: PartyPanelProps) {
  if (characters.length === 0) return null;

  return (
    <div className="p-3 border-b border-shadow-medium shrink-0">
      <h3 className="text-xs text-parchment-dark uppercase tracking-wider mb-2">
        Party
      </h3>
      <div className="space-y-2">
        {characters.map((char) => {
          const hpPercent = (char.hp_current / char.hp_max) * 100;
          const isSelected = char.id === selectedId;

          return (
            <button
              key={char.id}
              onClick={() => onSelect(char.id)}
              className={`w-full text-left rounded-lg p-2 transition-colors ${
                isSelected
                  ? "bg-shadow-medium border border-gold-dim"
                  : "bg-shadow hover:bg-shadow-light border border-transparent"
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <span
                  className={`text-sm font-[family-name:var(--font-display)] ${
                    isSelected ? "text-gold" : "text-parchment"
                  }`}
                >
                  {char.name}
                </span>
                <div className="flex items-center gap-1">
                  {!char.is_human_controlled && (
                    <span className="text-[10px] px-1 py-0.5 rounded bg-gold/10 text-gold-dim">
                      AI
                    </span>
                  )}
                  {char.conditions.length > 0 && (
                    <span className="text-[10px] px-1 py-0.5 rounded bg-crimson/20 text-crimson-light">
                      {char.conditions.length}
                    </span>
                  )}
                </div>
              </div>

              {/* HP bar */}
              <div className="h-1.5 bg-shadow-light rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${
                    hpPercent > 50
                      ? "bg-emerald"
                      : hpPercent > 25
                        ? "bg-gold"
                        : "bg-crimson"
                  }`}
                  style={{ width: `${Math.max(0, hpPercent)}%` }}
                />
              </div>
              <div className="flex justify-between mt-0.5">
                <span className="text-[10px] text-parchment-dark">
                  {char.race} {char.character_class}
                </span>
                <span className="text-[10px] text-parchment-dark">
                  {char.hp_current}/{char.hp_max}
                </span>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
