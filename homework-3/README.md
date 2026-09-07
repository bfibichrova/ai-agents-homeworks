# CV Entity Extraction Agent

ReAct agent postavený na **LangGraph** + **LangChain**, který extrahuje strukturované entity z nestrukturovaných textů životopisů a ukládá je do **SQLite databáze** přes **MCP**.

## Architektura

```
User input (CV text)
        ↓
   ReAct Agent (LangGraph)
        ↓
┌───────────────────────────────────┐
│  Tool 1: extract_cv_entities      │  custom @tool — LLM + Pydantic
│  Tool 2: mcp__sqlite__*           │  MCP SQLite server
└───────────────────────────────────┘
        ↓
   SQLite DB (candidates.db)
```

## ReAct cyklus

```
Thought → Action (extract_cv_entities) → Observation
Thought → Action (sqlite INSERT)        → Observation
Thought → Final Answer
```

## Extrahované entity

| Pole | Popis |
|---|---|
| `name` | Celé jméno kandidáta |
| `email` | E-mailová adresa |
| `phone` | Telefon |
| `location` | Město / region |
| `skills` | Seznam technických dovedností |
| `languages` | Jazyky |
| `experience_years` | Celková délka praxe (roky) |
| `last_position` | Poslední pracovní pozice |
| `education` | Nejvyšší dosažené vzdělání |
| `summary` | Jednověté shrnutí profilu |

## Instalace

```bash
# Naklonuj / přejdi do složky
cd homework-3

# Instaluj závislosti přes uv
uv sync

# Nebo přes pip
pip install -e .
```

## Konfigurace

Vytvoř soubor `.env` ve složce `homework-3/`:

```env
OPENROUTER_API_KEY=sk-or-...
```

API klíč získáš na [openrouter.ai](https://openrouter.ai) (free tier stačí).

## Spuštění

```bash
uv run main.py
# nebo
python main.py
```

## Příklady použití

**Zpracování životopisu:**
```
You: Jan Novák, jan.novak@email.cz, +420 777 123 456
     Praha | 6 let zkušeností
     Senior Python Developer @ Škoda Auto (2021–dosud)
     Předtím: Backend Developer @ Avast (2019–2021)
     Dovednosti: Python, FastAPI, PostgreSQL, Docker, Kubernetes
     Jazyky: čeština (rodilý), angličtina (C1)
     VŠE Praha, Ing. Informační systémy, 2019
```

**Dotazování databáze:**
```
You: list all candidates
You: find candidates with Python skills
You: how many candidates are from Praha?
```

## Struktura projektu

```
homework-3/
├── main.py           # hlavní agent
├── pyproject.toml    # závislosti
├── .env              # API klíče (neverzovat!)
├── candidates.db     # SQLite databáze (vznikne automaticky)
└── README.md
```

## Rozšíření na konverzačního agenta (fáze B)

Pro přidání paměti mezi dotazy stačí:

```python
from langgraph.checkpoint.memory import MemorySaver

agent = create_react_agent(
    llm,
    tools=tools,
    prompt=SYSTEM_PROMPT,
    checkpointer=MemorySaver(),          # +1 řádek
)

config = {"configurable": {"thread_id": "session-1"}}   # +1 řádek
result = await agent.ainvoke({"messages": [...]}, config=config)  # +1 arg
```
