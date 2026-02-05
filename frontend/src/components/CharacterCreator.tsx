"use client";

import { useState } from "react";
import * as api from "@/lib/api";

interface CharacterCreatorProps {
  sessionId: string;
  onCreated: () => void;
}

const races = [
  "human", "elf", "dwarf", "halfling", "gnome",
  "half-elf", "half-orc", "tiefling", "dragonborn",
];

const classes = [
  "barbarian", "bard", "cleric", "druid", "fighter", "monk",
  "paladin", "ranger", "rogue", "sorcerer", "warlock", "wizard",
];

export function CharacterCreator({ sessionId, onCreated }: CharacterCreatorProps) {
  const [expanded, setExpanded] = useState(false);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({
    name: "",
    race: "human",
    character_class: "fighter",
    strength: 14,
    dexterity: 12,
    constitution: 13,
    intelligence: 10,
    wisdom: 10,
    charisma: 8,
    is_human_controlled: true,
  });

  const handleCreate = async () => {
    if (!form.name.trim()) return;
    setCreating(true);
    try {
      await api.createCharacter(sessionId, form);
      setForm((f) => ({ ...f, name: "" }));
      setExpanded(false);
      onCreated();
    } catch (err) {
      alert(err instanceof Error ? err.message : "Failed to create character");
    } finally {
      setCreating(false);
    }
  };

  const totalPoints =
    form.strength + form.dexterity + form.constitution +
    form.intelligence + form.wisdom + form.charisma;

  if (!expanded) {
    return (
      <button
        onClick={() => setExpanded(true)}
        className="px-6 py-3 border border-dashed border-gold-dim text-gold-dim
                   hover:text-gold hover:border-gold rounded-lg
                   font-[family-name:var(--font-display)] tracking-wider transition-colors"
      >
        + Create Character
      </button>
    );
  }

  return (
    <div className="w-full max-w-2xl bg-shadow-light border border-shadow-medium rounded-lg p-6 animate-fade-in-up">
      <h3 className="font-[family-name:var(--font-display)] text-xl text-gold mb-4">
        Create Character
      </h3>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {/* Name */}
        <div className="sm:col-span-2">
          <label className="block text-sm text-parchment-dark mb-1">Name</label>
          <input
            type="text"
            value={form.name}
            onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
            placeholder="Thorgrim Ironforge"
            className="w-full bg-shadow border border-shadow-medium rounded px-3 py-2
                       text-parchment placeholder-ink-light focus:outline-none focus:border-gold-dim"
          />
        </div>

        {/* Race */}
        <div>
          <label className="block text-sm text-parchment-dark mb-1">Race</label>
          <select
            value={form.race}
            onChange={(e) => setForm((f) => ({ ...f, race: e.target.value }))}
            className="w-full bg-shadow border border-shadow-medium rounded px-3 py-2
                       text-parchment focus:outline-none focus:border-gold-dim capitalize"
          >
            {races.map((r) => (
              <option key={r} value={r} className="capitalize">
                {r}
              </option>
            ))}
          </select>
        </div>

        {/* Class */}
        <div>
          <label className="block text-sm text-parchment-dark mb-1">Class</label>
          <select
            value={form.character_class}
            onChange={(e) =>
              setForm((f) => ({ ...f, character_class: e.target.value }))
            }
            className="w-full bg-shadow border border-shadow-medium rounded px-3 py-2
                       text-parchment focus:outline-none focus:border-gold-dim capitalize"
          >
            {classes.map((c) => (
              <option key={c} value={c} className="capitalize">
                {c}
              </option>
            ))}
          </select>
        </div>

        {/* Ability scores */}
        <div className="sm:col-span-2">
          <div className="flex items-center justify-between mb-2">
            <label className="text-sm text-parchment-dark">
              Ability Scores
            </label>
            <span className="text-xs text-parchment-dark">
              Total: {totalPoints} (standard array: 72)
            </span>
          </div>
          <div className="grid grid-cols-3 gap-3">
            {(["strength", "dexterity", "constitution", "intelligence", "wisdom", "charisma"] as const).map(
              (ability) => (
                <div key={ability} className="text-center">
                  <label className="block text-xs text-parchment-dark uppercase mb-1">
                    {ability.slice(0, 3)}
                  </label>
                  <input
                    type="number"
                    min={3}
                    max={18}
                    value={form[ability]}
                    onChange={(e) =>
                      setForm((f) => ({
                        ...f,
                        [ability]: parseInt(e.target.value) || 8,
                      }))
                    }
                    className="w-full bg-shadow border border-shadow-medium rounded px-2 py-1
                               text-parchment text-center focus:outline-none focus:border-gold-dim"
                  />
                  <span className="text-xs text-gold-dim">
                    {(() => {
                      const mod = Math.floor((form[ability] - 10) / 2);
                      return mod >= 0 ? `+${mod}` : `${mod}`;
                    })()}
                  </span>
                </div>
              )
            )}
          </div>
        </div>

        {/* Human/AI toggle */}
        <div className="sm:col-span-2">
          <label className="flex items-center gap-3 cursor-pointer">
            <div
              className={`w-10 h-5 rounded-full transition-colors relative ${
                form.is_human_controlled ? "bg-emerald" : "bg-gold-dim"
              }`}
              onClick={() =>
                setForm((f) => ({
                  ...f,
                  is_human_controlled: !f.is_human_controlled,
                }))
              }
            >
              <div
                className={`w-4 h-4 rounded-full bg-parchment absolute top-0.5 transition-transform ${
                  form.is_human_controlled ? "left-0.5" : "left-5.5"
                }`}
              />
            </div>
            <span className="text-sm text-parchment">
              {form.is_human_controlled ? "Human Player" : "AI Agent Player"}
            </span>
          </label>
        </div>
      </div>

      {/* Actions */}
      <div className="flex gap-3 mt-6">
        <button
          onClick={handleCreate}
          disabled={!form.name.trim() || creating}
          className="flex-1 py-2 bg-emerald hover:bg-emerald/80 disabled:opacity-50
                     text-parchment rounded font-[family-name:var(--font-display)]
                     tracking-wider transition-colors"
        >
          {creating ? "Creating..." : "Create Character"}
        </button>
        <button
          onClick={() => setExpanded(false)}
          className="px-4 py-2 border border-shadow-medium text-parchment-dark
                     hover:text-parchment rounded transition-colors"
        >
          Cancel
        </button>
      </div>
    </div>
  );
}
