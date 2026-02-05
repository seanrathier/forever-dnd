"use client";

import type { WorldState } from "@/lib/types";

interface WorldMapProps {
  world: WorldState;
}

export function WorldMap({ world }: WorldMapProps) {
  const locations = Object.values(world.locations);

  if (locations.length === 0) {
    return (
      <div className="p-4">
        <h3 className="text-xs text-parchment-dark uppercase tracking-wider mb-2">
          World Map
        </h3>
        <p className="text-xs text-ink-light italic text-center py-4">
          No locations discovered yet
        </p>
      </div>
    );
  }

  // Simple node-based map layout
  // Position nodes in a grid pattern based on their connections
  const nodePositions = calculateNodePositions(locations, world);

  return (
    <div className="p-4">
      <h3 className="text-xs text-parchment-dark uppercase tracking-wider mb-2">
        World Map
      </h3>
      <div className="relative h-48 bg-shadow rounded-lg overflow-hidden border border-shadow-medium">
        <svg className="w-full h-full" viewBox="0 0 400 200">
          {/* Connection lines */}
          {locations.map((loc) =>
            loc.connections.map((connId) => {
              const from = nodePositions[loc.id];
              const to = nodePositions[connId];
              if (!from || !to) return null;
              return (
                <line
                  key={`${loc.id}-${connId}`}
                  x1={from.x}
                  y1={from.y}
                  x2={to.x}
                  y2={to.y}
                  stroke="var(--color-shadow-medium)"
                  strokeWidth="2"
                  strokeDasharray="4,4"
                />
              );
            })
          )}

          {/* Location nodes */}
          {locations.map((loc) => {
            const pos = nodePositions[loc.id];
            if (!pos) return null;
            return (
              <g key={loc.id}>
                <circle
                  cx={pos.x}
                  cy={pos.y}
                  r="12"
                  fill={loc.visited ? "var(--color-gold-dim)" : "var(--color-shadow-medium)"}
                  stroke={loc.visited ? "var(--color-gold)" : "var(--color-ink-light)"}
                  strokeWidth="2"
                />
                <text
                  x={pos.x}
                  y={pos.y + 22}
                  textAnchor="middle"
                  fill="var(--color-parchment-dark)"
                  fontSize="9"
                  fontFamily="var(--font-body)"
                >
                  {loc.name.length > 15
                    ? loc.name.slice(0, 14) + "..."
                    : loc.name}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {/* Location list */}
      <div className="mt-2 space-y-1">
        {locations.map((loc) => (
          <div
            key={loc.id}
            className="text-xs text-parchment-dark px-2 py-1 rounded hover:bg-shadow-light"
            title={loc.description}
          >
            <span className={loc.visited ? "text-gold-dim" : "text-ink-light"}>
              {loc.visited ? "\u25C9" : "\u25CB"}
            </span>{" "}
            {loc.name}
          </div>
        ))}
      </div>
    </div>
  );
}

function calculateNodePositions(
  locations: { id: string; connections: string[] }[],
  world: WorldState
): Record<string, { x: number; y: number }> {
  const positions: Record<string, { x: number; y: number }> = {};
  const padding = 40;
  const width = 400 - padding * 2;
  const height = 200 - padding * 2;

  if (locations.length === 1) {
    positions[locations[0].id] = {
      x: 200,
      y: 100,
    };
    return positions;
  }

  // Simple force-directed-ish layout
  // Place first node at center, spread others around it
  const angleStep = (2 * Math.PI) / Math.max(locations.length - 1, 1);
  const radius = Math.min(width, height) / 3;

  locations.forEach((loc, i) => {
    if (i === 0) {
      positions[loc.id] = { x: 200, y: 100 };
    } else {
      const angle = angleStep * (i - 1) - Math.PI / 2;
      positions[loc.id] = {
        x: Math.round(200 + radius * Math.cos(angle)),
        y: Math.round(100 + radius * Math.sin(angle)),
      };
    }
  });

  return positions;
}
