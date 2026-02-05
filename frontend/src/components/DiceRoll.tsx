"use client";

import { useEffect, useState } from "react";
import type { DiceRollResult } from "@/lib/types";

interface DiceRollDisplayProps {
  rolls: DiceRollResult[];
}

export function DiceRollDisplay({ rolls }: DiceRollDisplayProps) {
  const [animating, setAnimating] = useState(false);

  useEffect(() => {
    if (rolls.length > 0) {
      setAnimating(true);
      const timer = setTimeout(() => setAnimating(false), 800);
      return () => clearTimeout(timer);
    }
  }, [rolls]);

  if (rolls.length === 0) return null;

  return (
    <div className="px-6 py-3 bg-shadow-light border-t border-shadow-medium shrink-0">
      <div className="flex items-center gap-2 mb-2">
        <DiceIcon className="w-4 h-4 text-gold-dim" />
        <span className="text-xs text-parchment-dark uppercase tracking-wider">
          Dice Rolls
        </span>
      </div>
      <div className="flex flex-wrap gap-3">
        {rolls.map((roll, i) => (
          <div
            key={i}
            className={`bg-shadow rounded-lg p-2 border ${
              roll.is_critical_hit
                ? "border-gold animate-pulse-glow"
                : roll.is_critical_miss
                  ? "border-crimson"
                  : roll.success === true
                    ? "border-emerald/50"
                    : roll.success === false
                      ? "border-crimson/50"
                      : "border-shadow-medium"
            } ${animating ? "animate-fade-in-up" : ""}`}
            style={{ animationDelay: `${i * 100}ms` }}
          >
            {/* Description */}
            {roll.request.description && (
              <p className="text-xs text-parchment-dark mb-1 max-w-48 truncate">
                {roll.request.description}
              </p>
            )}

            {/* Dice values */}
            <div className="flex items-center gap-2">
              <div className="flex gap-1">
                {roll.individual_rolls.map((val, j) => (
                  <span
                    key={j}
                    className={`inline-flex items-center justify-center w-7 h-7
                      rounded bg-shadow-light text-sm font-[family-name:var(--font-display)]
                      ${animating ? "animate-dice-roll" : ""}
                      ${
                        val === 20
                          ? "text-gold border border-gold"
                          : val === 1
                            ? "text-crimson border border-crimson"
                            : "text-parchment border border-shadow-medium"
                      }`}
                    style={{ animationDelay: `${j * 50}ms` }}
                  >
                    {val}
                  </span>
                ))}
              </div>

              {roll.request.modifier !== 0 && (
                <span className="text-xs text-parchment-dark">
                  {roll.request.modifier > 0 ? "+" : ""}
                  {roll.request.modifier}
                </span>
              )}

              <span className="text-parchment-dark">=</span>

              <span
                className={`text-lg font-[family-name:var(--font-display)] font-bold ${
                  roll.is_critical_hit
                    ? "text-gold"
                    : roll.is_critical_miss
                      ? "text-crimson"
                      : "text-parchment"
                }`}
              >
                {roll.total}
              </span>
            </div>

            {/* Result badge */}
            {(roll.is_critical_hit ||
              roll.is_critical_miss ||
              roll.success !== null) && (
              <div className="mt-1">
                {roll.is_critical_hit && (
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-gold/20 text-gold font-bold">
                    CRITICAL HIT!
                  </span>
                )}
                {roll.is_critical_miss && (
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-crimson/20 text-crimson-light font-bold">
                    CRITICAL MISS!
                  </span>
                )}
                {roll.success === true && !roll.is_critical_hit && (
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald/20 text-emerald">
                    Success
                  </span>
                )}
                {roll.success === false && !roll.is_critical_miss && (
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-crimson/20 text-crimson-light">
                    Failure
                  </span>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

function DiceIcon({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <rect x="3" y="3" width="18" height="18" rx="3" />
      <circle cx="8" cy="8" r="1.5" fill="currentColor" />
      <circle cx="16" cy="8" r="1.5" fill="currentColor" />
      <circle cx="8" cy="16" r="1.5" fill="currentColor" />
      <circle cx="16" cy="16" r="1.5" fill="currentColor" />
      <circle cx="12" cy="12" r="1.5" fill="currentColor" />
    </svg>
  );
}
