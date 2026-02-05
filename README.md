# Forever DnD

A turn-based D&D-style game powered by LLM agents. An AI Dungeon Master runs an open-world sandbox while NPC agents bring characters to life -- all using real D&D 5e dice mechanics.

## Features

- **AI Dungeon Master**: An LLM agent narrates scenes, adjudicates rules, and builds the world on the fly
- **NPC Agents**: Each NPC has its own personality, goals, and decision-making powered by LLM
- **Mixed Players**: Support for human players and LLM-controlled player characters (up to 6)
- **Real Dice Mechanics**: Server-side D&D 5e dice simulation (d20 rolls, advantage, crits, etc.)
- **Open World Sandbox**: The DM agent procedurally generates and expands the world as players explore
- **Rich Web UI**: Dark fantasy themed interface with narrative feed, character sheets, and maps

## Architecture

- **Backend**: Python / FastAPI with WebSocket support
- **Frontend**: Next.js / React with TypeScript and Tailwind CSS
- **Database**: SQLite (dev) / PostgreSQL (production)
- **LLM**: Provider-agnostic adapter (Anthropic Claude, OpenAI GPT)

## Getting Started

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Add your API keys
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Environment Variables

Create a `backend/.env` file:

```
ANTHROPIC_API_KEY=your-key-here
OPENAI_API_KEY=your-key-here
DATABASE_URL=sqlite+aiosqlite:///./game.db
```

## Documentation

See [docs/SPEC.md](docs/SPEC.md) for the full game specification.
