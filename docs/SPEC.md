# DnD LLM Agent Game -- High-Level Specification

## 1. Game Concept

A turn-based Dungeons & Dragons-style game where:

- A **Dungeon Master (DM) agent** (LLM) runs the world, narrates scenes, adjudicates rules, and controls the environment
- **NPC agents** (LLM) play non-player characters with distinct personalities, goals, and knowledge
- **Players** are a mix of human users (via rich web UI) and LLM-controlled player characters
- The world is an **open sandbox** that the DM agent builds and expands on the fly
- Combat and skill checks use **real D&D 5e dice mechanics** simulated server-side
- Up to **6 concurrent players** per session

---

## 2. System Architecture

```mermaid
graph TB
    subgraph clients [Client Layer]
        WebUI[Rich Web UI]
        AgentPlayer[LLM Player Agent]
    end

    subgraph server [Game Server]
        API[API Gateway]
        TurnMgr[Turn Manager]
        DiceEngine[Dice Engine]
        RulesEngine[Rules Engine]
        StateMgr[State Manager]
    end

    subgraph agents [LLM Agent Layer]
        DM[DM Agent]
        NPC1[NPC Agent 1]
        NPC2[NPC Agent 2]
        NPCN[NPC Agent N]
    end

    subgraph persistence [Persistence Layer]
        DB[(Database)]
        WorldData[World State]
        History[Turn History]
    end

    subgraph llm [LLM Provider Layer]
        Adapter[Provider Adapter]
        Claude[Anthropic Claude]
        GPT[OpenAI GPT]
        Other[Other Providers]
    end

    WebUI --> API
    AgentPlayer --> API
    API --> TurnMgr
    TurnMgr --> DiceEngine
    TurnMgr --> RulesEngine
    TurnMgr --> StateMgr
    TurnMgr --> DM
    TurnMgr --> NPC1
    TurnMgr --> NPC2
    TurnMgr --> NPCN
    DM --> Adapter
    NPC1 --> Adapter
    NPC2 --> Adapter
    NPCN --> Adapter
    Adapter --> Claude
    Adapter --> GPT
    Adapter --> Other
    StateMgr --> DB
    DB --> WorldData
    DB --> History
```

---

## 3. Core Components

### 3.1 Game Server

- **Tech**: Python with FastAPI (async, WebSocket support)
- **Responsibilities**: Turn orchestration, action validation, state persistence, player session management
- **API types**: REST for actions/queries, WebSockets for real-time turn updates and chat

### 3.2 Turn Manager

Central coordinator that enforces the turn cycle:

```mermaid
stateDiagram-v2
    [*] --> WaitingForActions: Turn begins
    WaitingForActions --> CollectingActions: Players notified
    CollectingActions --> CollectingActions: Receive action
    CollectingActions --> DMProcessing: All actions in OR timeout
    DMProcessing --> DiceResolution: DM determines checks needed
    DiceResolution --> DMNarration: Rolls resolved
    DMNarration --> NPCPhase: DM narrates outcomes
    NPCPhase --> DMProcessNPC: NPC agents respond
    DMProcessNPC --> TurnComplete: DM narrates NPC actions
    TurnComplete --> [*]: State saved, next turn
```

- **Action window**: Configurable timeout (default 60s) for human players to submit actions
- **LLM player agents**: Submit actions automatically (with a small artificial delay for pacing)
- **Ordering**: DM determines narrative action order from the batch of submitted actions

### 3.3 DM Agent

The DM agent is the heart of the game. It receives structured prompts containing:

- **System prompt**: D&D 5e rules reference, DM behavior guidelines, world-building instructions, tone/style directives
- **World state**: Current scene, location, environment details, active quests, world lore built so far
- **Character state**: All PCs and NPCs present -- stats, HP, inventory, conditions, positions
- **Turn history**: Last 3-5 turns of summarized context (to manage token budget)
- **Player actions**: The batch of actions for the current turn

The DM agent returns structured output:

- **Narrative text** (the scene description players see)
- **State mutations** (structured JSON: HP changes, inventory updates, position changes, new NPCs/items introduced, world expansion data)
- **Dice requests** (what checks/rolls are needed before it can finalize the narrative)

Key design: The DM agent may be called **twice per turn** -- once to determine what dice rolls are needed, and again with the roll results to produce final narrative. This keeps the dice mechanics honest (server rolls, not the LLM).

### 3.4 NPC Agents

Each active NPC gets a prompt containing:

- **System prompt**: Personality, goals, knowledge, speech patterns, combat tendencies
- **Visible scene**: Only what this NPC can perceive (not full game state -- fog of war)
- **Recent events**: What just happened this turn
- **Available actions**: Context-appropriate options (combat actions, dialogue, flee, etc.)

NPCs return:

- **Action declaration** (what they do)
- **Dialogue** (if any, in character)
- **Internal reasoning** (hidden from players, used for consistency tracking)

Design choice: A single LLM call can control multiple minor NPCs (e.g., a group of goblins). Major NPCs (quest givers, villains, allies) get individual calls for richer personality.

### 3.5 Dice Engine

Server-side implementation of D&D 5e dice mechanics:

- Standard dice: d4, d6, d8, d10, d12, d20, d100
- Attack rolls: d20 + modifiers vs. AC
- Damage rolls: weapon/spell dice + modifiers
- Saving throws: d20 + save modifier vs. DC
- Skill checks: d20 + skill modifier vs. DC
- Advantage/disadvantage: roll 2d20, take higher/lower
- Critical hits: double damage dice on natural 20
- Initiative: d20 + DEX modifier for combat ordering

The DM agent requests rolls in structured format (e.g., `{type: "attack", attacker: "Thorg", target: "Goblin_1", modifier: 5}`), the server rolls and returns results, and the DM narrates accordingly.

### 3.6 Rules Engine

Validates and enforces D&D 5e rules:

- Movement range per turn
- Spell slot tracking and usage
- Action economy (action, bonus action, reaction, movement per turn)
- Condition effects (stunned, poisoned, etc.)
- Line-of-sight and range for attacks/spells
- Character level and class ability validation

This layer prevents the LLM from "hallucinating" impossible actions. The DM agent proposes state changes, and the Rules Engine validates them before they are committed.

### 3.7 LLM Provider Adapter

An abstraction layer so the game is not locked to a single LLM:

- Common interface: `send_prompt(system, messages, config) -> response`
- Provider implementations: Anthropic Claude, OpenAI GPT, and easily extensible to others
- Configuration per agent: The DM agent could use a more capable model, NPCs could use a faster/cheaper model
- Token budget management: Track usage, truncate history when approaching limits
- Retry logic and fallback: If primary provider fails, fall back to secondary

---

## 4. Data Model

### 4.1 Game Session

- Session ID, name, creation date, status (active/paused/complete)
- Configuration: max players, turn timeout, difficulty, world seed/theme
- Current turn number

### 4.2 Characters (PCs and NPCs)

- ID, name, race, class, level
- Stats: STR, DEX, CON, INT, WIS, CHA (and derived modifiers)
- HP (current/max), AC, speed
- Inventory: items with properties
- Abilities/spells: class features, spell list, spell slots (current/max)
- Conditions: active status effects with duration
- Position: current location in the world
- Is human-controlled (boolean)
- For NPCs: personality prompt, goals, faction, disposition toward players

### 4.3 World State

- **Locations**: Graph of connected areas (rooms, regions, towns) with descriptions, contents, and connections
- **Active scene**: Current location, environment description, lighting, hazards
- **World lore**: DM-generated history, factions, ongoing events (built up over play)
- **Encounters**: Active combat or social encounters with participant tracking
- **Items/objects**: Environmental interactables, loot tables

### 4.4 Turn History

- Turn number, timestamp
- Player actions submitted (raw text)
- Dice rolls and results
- DM narrative output
- State mutations applied
- Summarized version (for feeding back into LLM context window efficiently)

---

## 5. Rich Web UI

### 5.1 Layout

- **Main panel**: Scrolling narrative feed (DM narration, player actions, NPC dialogue) styled like a chat/journal
- **Side panel**: Character sheet (stats, HP, inventory, spells, conditions) -- live updating
- **Map panel**: Simple top-down tile/zone map showing current location and known areas (generated from the world graph)
- **Action bar**: Text input for free-form actions + quick-action buttons (Attack, Cast Spell, Use Item, Talk, Move)
- **Turn indicator**: Shows current turn phase (waiting for players, DM processing, NPC phase) with timer
- **Party panel**: Overview of all players -- names, HP bars, conditions, online status

### 5.2 Tech Stack

- **Frontend**: React (or Next.js) with TypeScript
- **Real-time**: WebSocket connection for live turn updates, typing indicators, narrative streaming
- **Styling**: Tailwind CSS with a dark fantasy theme (parchment textures, medieval typography)
- **Map rendering**: Canvas-based or SVG tile map (simple grid, not full 3D)

### 5.3 Player Experience

- Players join a session via invite link
- Choose to play as human or let an LLM agent pilot their character
- During the action phase, type free-form actions or use quick buttons
- Watch the DM narrate results in real-time (streamed token by token for dramatic effect)
- View dice roll results with visual dice animations
- Browse character sheet, manage inventory between turns

---

## 6. Open World Sandbox Design

Since the world is generated on the fly by the DM agent:

- **World graph**: Start with a single location node. As players explore, the DM generates new connected locations and adds them to the graph
- **Consistency**: The DM agent receives all previously generated world lore and location data, ensuring it builds a consistent world
- **World memory**: A summarization system that compresses old world data so the LLM context window stays manageable as the world grows
- **Seeding**: The human game creator provides a theme/setting seed (e.g., "dark medieval fantasy, undead plague, coastal kingdom") that the DM uses as a foundation
- **Persistence**: All generated world data is saved to the database so sessions can be paused and resumed

---

## 7. Key Design Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Dice rolls | Server-side, real D&D 5e | Fairness, verifiability, authentic feel |
| DM-dice separation | DM requests rolls, server executes | Prevents LLM from faking outcomes |
| NPC fog of war | NPCs only see what they should | More realistic NPC behavior |
| World generation | On-the-fly by DM agent | Maximum flexibility, emergent gameplay |
| LLM provider | Adapter pattern, start with Claude | Flexibility to swap or mix providers |
| State storage | Database (SQLite for v1, PostgreSQL for scale) | Persistence across sessions |

---

## 8. Development Phases

**Phase 1 -- Core Engine (MVP)**

- Game server with turn manager
- DM agent with basic system prompt
- Dice engine (core rolls)
- Simple game state (1 location, basic combat)
- API endpoints (REST)
- 1-2 human players via API/simple UI

**Phase 2 -- Full Mechanics**

- Rules engine (action economy, spell slots, conditions)
- NPC agents with personality
- LLM player agent support
- World graph with exploration/generation
- Turn history and context management

**Phase 3 -- Rich Web UI**

- React frontend with full layout
- WebSocket real-time updates
- Character sheet, inventory management
- Map visualization
- Dice roll animations
- Session management (create, join, pause, resume)

**Phase 4 -- Polish and Scale**

- Multi-provider LLM support
- World memory summarization for long campaigns
- Advanced NPCs (factions, long-term goals)
- Multiple concurrent sessions
- Player authentication and profiles

---

## 9. File Structure (Proposed)

```
dnd/
  backend/
    app/
      main.py              # FastAPI app entry
      api/
        routes.py           # REST + WebSocket endpoints
      core/
        turn_manager.py     # Turn orchestration
        dice_engine.py      # D&D dice mechanics
        rules_engine.py     # Rules validation
        state_manager.py    # Game state CRUD
      agents/
        dm_agent.py         # DM agent prompt + logic
        npc_agent.py        # NPC agent prompt + logic
        player_agent.py     # LLM player agent
      llm/
        adapter.py          # Provider abstraction
        anthropic.py        # Claude implementation
        openai.py           # GPT implementation
      models/
        game.py             # Game session model
        character.py        # PC/NPC model
        world.py            # World/location model
        turn.py             # Turn/action model
      db/
        database.py         # DB connection
        migrations/         # Schema migrations
    requirements.txt
  frontend/
    src/
      components/           # React components
      hooks/                # Custom hooks (WebSocket, game state)
      pages/                # Page routes
      styles/               # Tailwind + theme
    package.json
  docs/
    SPEC.md                 # This specification
  README.md
```
