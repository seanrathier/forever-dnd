"use client";

import type { Character } from "@/lib/types";

interface CharacterSheetProps {
  character: Character;
}

export function CharacterSheet({ character }: CharacterSheetProps) {
  const abilities = [
    { key: "strength", label: "STR", value: character.ability_scores.strength },
    { key: "dexterity", label: "DEX", value: character.ability_scores.dexterity },
    { key: "constitution", label: "CON", value: character.ability_scores.constitution },
    { key: "intelligence", label: "INT", value: character.ability_scores.intelligence },
    { key: "wisdom", label: "WIS", value: character.ability_scores.wisdom },
    { key: "charisma", label: "CHA", value: character.ability_scores.charisma },
  ];

  const modifier = (score: number) => {
    const mod = Math.floor((score - 10) / 2);
    return mod >= 0 ? `+${mod}` : `${mod}`;
  };

  const hpPercent = (character.hp_current / character.hp_max) * 100;
  const hpColor =
    hpPercent > 50
      ? "bg-emerald"
      : hpPercent > 25
        ? "bg-gold"
        : "bg-crimson";

  return (
    <div className="p-4 space-y-4">
      {/* Name and class */}
      <div>
        <h3 className="font-[family-name:var(--font-display)] text-lg text-gold">
          {character.name}
        </h3>
        <p className="text-sm text-parchment-dark">
          Level {character.level} {character.race} {character.character_class}
        </p>
      </div>

      {/* HP Bar */}
      <div>
        <div className="flex justify-between text-xs text-parchment-dark mb-1">
          <span>HP</span>
          <span>
            {character.hp_current} / {character.hp_max}
          </span>
        </div>
        <div className="h-3 bg-shadow rounded-full overflow-hidden">
          <div
            className={`h-full ${hpColor} transition-all duration-500 rounded-full`}
            style={{ width: `${Math.max(0, hpPercent)}%` }}
          />
        </div>
      </div>

      {/* AC and Speed */}
      <div className="grid grid-cols-2 gap-3">
        <div className="bg-shadow rounded-lg p-2 text-center">
          <p className="text-xs text-parchment-dark">AC</p>
          <p className="text-xl font-[family-name:var(--font-display)] text-parchment">
            {character.armor_class}
          </p>
        </div>
        <div className="bg-shadow rounded-lg p-2 text-center">
          <p className="text-xs text-parchment-dark">Speed</p>
          <p className="text-xl font-[family-name:var(--font-display)] text-parchment">
            {character.speed}ft
          </p>
        </div>
      </div>

      {/* Ability scores */}
      <div>
        <h4 className="text-xs text-parchment-dark mb-2 uppercase tracking-wider">
          Abilities
        </h4>
        <div className="grid grid-cols-3 gap-2">
          {abilities.map((a) => (
            <div
              key={a.key}
              className="bg-shadow rounded-lg p-2 text-center"
            >
              <p className="text-xs text-parchment-dark">{a.label}</p>
              <p className="text-lg font-[family-name:var(--font-display)] text-parchment">
                {a.value}
              </p>
              <p className="text-xs text-gold-dim">{modifier(a.value)}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Conditions */}
      {character.conditions.length > 0 && (
        <div>
          <h4 className="text-xs text-parchment-dark mb-2 uppercase tracking-wider">
            Conditions
          </h4>
          <div className="flex flex-wrap gap-1">
            {character.conditions.map((c, i) => (
              <span
                key={i}
                className="text-xs px-2 py-1 rounded bg-crimson/20 text-crimson-light"
              >
                {c.condition}
                {c.duration_turns !== null && ` (${c.duration_turns}t)`}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Inventory */}
      <div>
        <h4 className="text-xs text-parchment-dark mb-2 uppercase tracking-wider">
          Inventory
        </h4>
        {character.inventory.length === 0 ? (
          <p className="text-xs text-ink-light italic">Empty</p>
        ) : (
          <div className="space-y-1">
            {character.inventory.map((item) => (
              <div
                key={item.id}
                className="flex items-center justify-between text-sm py-1 px-2
                           bg-shadow rounded"
              >
                <span className="text-parchment">
                  {item.name}
                  {item.equipped && (
                    <span className="text-gold-dim text-xs ml-1">(E)</span>
                  )}
                </span>
                <span className="text-xs text-parchment-dark">
                  {item.item_type}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Spell Slots */}
      {Object.keys(character.spell_slots).length > 0 && (
        <div>
          <h4 className="text-xs text-parchment-dark mb-2 uppercase tracking-wider">
            Spell Slots
          </h4>
          <div className="space-y-1">
            {Object.entries(character.spell_slots).map(([level, slots]) => (
              <div
                key={level}
                className="flex items-center justify-between text-sm"
              >
                <span className="text-parchment-dark">Level {level}</span>
                <div className="flex gap-1">
                  {Array.from({ length: slots.maximum }).map((_, i) => (
                    <div
                      key={i}
                      className={`w-3 h-3 rounded-full border ${
                        i < slots.current
                          ? "bg-gold border-gold"
                          : "border-shadow-medium"
                      }`}
                    />
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
