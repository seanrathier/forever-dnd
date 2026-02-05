"use client";

import { use, useState } from "react";
import { useGameState } from "@/hooks/useGameState";
import { useWebSocket } from "@/hooks/useWebSocket";
import { NarrativeFeed } from "@/components/NarrativeFeed";
import { CharacterSheet } from "@/components/CharacterSheet";
import { ActionBar } from "@/components/ActionBar";
import { TurnIndicator } from "@/components/TurnIndicator";
import { PartyPanel } from "@/components/PartyPanel";
import { DiceRollDisplay } from "@/components/DiceRoll";
import { WorldMap } from "@/components/WorldMap";
import { CharacterCreator } from "@/components/CharacterCreator";

export default function GamePage({
  params,
}: {
  params: Promise<{ sessionId: string }>;
}) {
  const { sessionId } = use(params);
  const game = useGameState(sessionId);
  const [selectedCharId, setSelectedCharId] = useState<string | null>(null);
  const [showMap, setShowMap] = useState(false);

  const { connected } = useWebSocket({
    sessionId,
    onEvent: game.handleWebSocketEvent,
    autoConnect: game.session?.status === "active",
  });

  const selectedChar = selectedCharId
    ? game.characters.find((c) => c.id === selectedCharId) ?? null
    : game.characters.find((c) => !c.is_npc) ?? null;

  if (game.loading && !game.session) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-parchment-dark italic text-xl animate-pulse">
          Loading adventure...
        </p>
      </div>
    );
  }

  if (game.error && !game.session) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center gap-4">
        <p className="text-crimson text-xl">Failed to load adventure</p>
        <p className="text-parchment-dark">{game.error}</p>
        <a href="/" className="text-gold hover:text-gold-dim underline">
          Return to lobby
        </a>
      </div>
    );
  }

  const isLobby = game.session?.status === "lobby";

  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="bg-shadow-light border-b border-shadow-medium px-4 py-3 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-4">
          <a
            href="/"
            className="font-[family-name:var(--font-display)] text-gold text-lg hover:text-gold-dim transition-colors"
          >
            Forever DnD
          </a>
          <span className="text-parchment-dark">|</span>
          <h1 className="font-[family-name:var(--font-display)] text-parchment">
            {game.session?.name}
          </h1>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowMap(!showMap)}
            className={`px-3 py-1 text-sm rounded border transition-colors ${
              showMap
                ? "border-gold text-gold"
                : "border-shadow-medium text-parchment-dark hover:text-parchment"
            }`}
          >
            Map
          </button>
          <div
            className={`w-2 h-2 rounded-full ${
              connected ? "bg-emerald" : "bg-crimson"
            }`}
            title={connected ? "Connected" : "Disconnected"}
          />
        </div>
      </header>

      {/* Lobby view */}
      {isLobby && (
        <div className="flex-1 flex flex-col items-center justify-center p-8 gap-8">
          <h2 className="font-[family-name:var(--font-display)] text-3xl text-gold">
            Preparing the Adventure
          </h2>
          <p className="text-parchment-dark max-w-md text-center">
            Create your characters, then begin the adventure when ready.
            The AI Dungeon Master will generate an opening scene.
          </p>

          {/* Character creator */}
          <CharacterCreator
            sessionId={sessionId}
            onCreated={game.reload}
          />

          {/* Existing characters */}
          {game.characters.length > 0 && (
            <div className="w-full max-w-2xl">
              <h3 className="font-[family-name:var(--font-display)] text-xl text-parchment mb-3">
                Party ({game.characters.length}/
                {game.session?.config.max_players})
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {game.characters.map((c) => (
                  <div
                    key={c.id}
                    className="bg-shadow-light border border-shadow-medium rounded-lg p-3"
                  >
                    <p className="font-[family-name:var(--font-display)] text-parchment">
                      {c.name}
                    </p>
                    <p className="text-sm text-parchment-dark">
                      Lvl {c.level} {c.race} {c.character_class}
                    </p>
                    <p className="text-xs text-ink-light mt-1">
                      HP: {c.hp_current}/{c.hp_max} | AC: {c.armor_class}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Start button */}
          {game.characters.length > 0 && (
            <button
              onClick={game.startGame}
              disabled={game.loading}
              className="px-8 py-3 bg-crimson hover:bg-crimson-light disabled:opacity-50
                         text-parchment rounded-lg font-[family-name:var(--font-display)]
                         text-lg tracking-wider transition-colors animate-pulse-glow"
            >
              {game.loading ? "Starting..." : "Begin Adventure"}
            </button>
          )}
        </div>
      )}

      {/* Active game view */}
      {!isLobby && (
        <div className="flex-1 flex overflow-hidden">
          {/* Left: Narrative + Action Bar */}
          <div className="flex-1 flex flex-col min-w-0">
            <TurnIndicator
              phase={game.turnPhase}
              turn={game.currentTurn}
            />
            <NarrativeFeed
              narratives={game.narrative}
              history={game.history}
            />
            <DiceRollDisplay rolls={game.diceRolls} />
            <ActionBar
              sessionId={sessionId}
              playerId={selectedChar?.id ?? ""}
              phase={game.turnPhase}
              onSubmit={game.submitAction}
              onBeginTurn={game.beginTurn}
              onProcessTurn={game.processTurn}
            />
          </div>

          {/* Right sidebar */}
          <div className="w-80 border-l border-shadow-medium flex flex-col overflow-hidden shrink-0">
            {showMap && game.session?.world && (
              <div className="border-b border-shadow-medium">
                <WorldMap world={game.session.world} />
              </div>
            )}
            <PartyPanel
              characters={game.characters.filter((c) => !c.is_npc)}
              selectedId={selectedChar?.id ?? null}
              onSelect={setSelectedCharId}
            />
            {selectedChar && (
              <div className="flex-1 overflow-y-auto">
                <CharacterSheet character={selectedChar} />
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
