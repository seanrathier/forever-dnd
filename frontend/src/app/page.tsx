"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import * as api from "@/lib/api";
import type { SessionListItem } from "@/lib/types";

export default function HomePage() {
  const router = useRouter();
  const [sessions, setSessions] = useState<SessionListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState("");
  const [newTheme, setNewTheme] = useState("classic fantasy");

  const loadSessions = useCallback(async () => {
    try {
      const data = await api.listSessions();
      setSessions(data);
    } catch {
      // Server may not be running
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSessions();
  }, [loadSessions]);

  const handleCreate = async () => {
    if (!newName.trim()) return;
    try {
      const session = await api.createSession({
        name: newName,
        world_theme: newTheme,
      });
      router.push(`/game/${session.id}`);
    } catch (err) {
      alert(err instanceof Error ? err.message : "Failed to create session");
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-8">
      {/* Title */}
      <div className="text-center mb-12">
        <h1 className="font-[family-name:var(--font-display)] text-6xl font-bold text-gold mb-4 tracking-wide">
          Forever DnD
        </h1>
        <p className="text-parchment-dark text-lg italic">
          A D&D adventure powered by AI agents
        </p>
      </div>

      {/* Session list */}
      <div className="w-full max-w-2xl">
        <div className="flex items-center justify-between mb-6">
          <h2 className="font-[family-name:var(--font-display)] text-2xl text-parchment">
            Adventures
          </h2>
          <button
            onClick={() => setShowCreate(!showCreate)}
            className="px-4 py-2 bg-crimson hover:bg-crimson-light text-parchment rounded
                       font-[family-name:var(--font-display)] text-sm tracking-wider
                       transition-colors duration-200"
          >
            New Adventure
          </button>
        </div>

        {/* Create form */}
        {showCreate && (
          <div className="bg-shadow-light border border-shadow-medium rounded-lg p-6 mb-6 animate-fade-in-up">
            <div className="mb-4">
              <label className="block text-parchment-dark text-sm mb-1">
                Adventure Name
              </label>
              <input
                type="text"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="The Lost Mines of Phandelver"
                className="w-full bg-shadow border border-shadow-medium rounded px-3 py-2
                           text-parchment placeholder-ink-light focus:outline-none
                           focus:border-gold-dim"
              />
            </div>
            <div className="mb-4">
              <label className="block text-parchment-dark text-sm mb-1">
                World Theme
              </label>
              <select
                value={newTheme}
                onChange={(e) => setNewTheme(e.target.value)}
                className="w-full bg-shadow border border-shadow-medium rounded px-3 py-2
                           text-parchment focus:outline-none focus:border-gold-dim"
              >
                <option value="classic fantasy">Classic Fantasy</option>
                <option value="dark medieval fantasy, undead plague">
                  Dark Medieval (Undead Plague)
                </option>
                <option value="coastal kingdom, pirates and sea monsters">
                  Coastal Kingdom (Pirates)
                </option>
                <option value="arctic wilderness, frozen wasteland">
                  Frozen Wasteland
                </option>
                <option value="desert kingdom, ancient tombs">
                  Desert Kingdom
                </option>
              </select>
            </div>
            <button
              onClick={handleCreate}
              className="w-full py-2 bg-emerald hover:bg-emerald/80 text-parchment rounded
                         font-[family-name:var(--font-display)] tracking-wider transition-colors"
            >
              Begin Adventure
            </button>
          </div>
        )}

        {/* Session cards */}
        {loading ? (
          <p className="text-center text-parchment-dark italic">
            Searching for adventures...
          </p>
        ) : sessions.length === 0 ? (
          <div className="text-center py-12 border border-dashed border-shadow-medium rounded-lg">
            <p className="text-parchment-dark italic text-lg mb-2">
              No adventures yet
            </p>
            <p className="text-ink-light text-sm">
              Create a new adventure to begin your quest
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {sessions.map((s) => (
              <button
                key={s.id}
                onClick={() => router.push(`/game/${s.id}`)}
                className="w-full text-left bg-shadow-light hover:bg-shadow-medium
                           border border-shadow-medium rounded-lg p-4
                           transition-colors duration-200 group"
              >
                <div className="flex items-center justify-between">
                  <h3 className="font-[family-name:var(--font-display)] text-lg text-parchment group-hover:text-gold transition-colors">
                    {s.name}
                  </h3>
                  <span
                    className={`text-xs px-2 py-1 rounded ${
                      s.status === "active"
                        ? "bg-emerald/20 text-emerald"
                        : s.status === "lobby"
                          ? "bg-gold/20 text-gold"
                          : "bg-shadow-medium text-parchment-dark"
                    }`}
                  >
                    {s.status}
                  </span>
                </div>
                <div className="flex gap-4 mt-2 text-sm text-parchment-dark">
                  <span>Turn {s.current_turn}</span>
                  <span>
                    {s.player_count}/{s.max_players} players
                  </span>
                </div>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Footer */}
      <footer className="mt-16 text-ink-light text-xs">
        Powered by LLM agents
      </footer>
    </div>
  );
}
