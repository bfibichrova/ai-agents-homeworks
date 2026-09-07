import asyncio
import os
import sys
from typing import Annotated

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

load_dotenv()

# Windows terminal UTF-8 fix
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")


# model
# free modely s tool calling + structured output podporou:
#   "dots-studio/dots-3-note-preview:free"
#   "liquid/lfm-2.5-2.6b:free"
#   "nvidia/nemotron-3-super-120b-a12b:free"
#   "google/gemma-4-31b-it:free"
llm = ChatOpenAI(
    model="dots-studio/dots-3-note-preview:free",
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY", "no-key"),
    max_retries=3,
)


# structured output schema — extrahované entity z CV
class CVEntities(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    skills: list[str] = []
    languages: list[str] = []
    experience_years: int | None = None
    last_position: str | None = None
    education: str | None = None
    summary: str | None = None


# tools
@tool(
    "extract_cv_entities",
    description="Extract structured entities (name, email, skills, experience, etc.) from raw CV text.",
)
def extract_cv_entities(
    cv_text: Annotated[str, "Raw unstructured CV text to extract entities from"],
) -> str:
    """Parse unstructured CV text into structured JSON entities.

    Args:
        cv_text: Raw unstructured CV text to parse.

    Returns:
        JSON string with fields: name, email, phone, location, skills,
        languages, experience_years, last_position, education, summary.
    """
    extraction_llm = llm.with_structured_output(CVEntities)
    prompt = (
        "Extract all relevant information from the following CV text. "
        "Return only what is explicitly stated — do not infer or fabricate. "
        "If a field is not present, leave it null or empty.\n\n"
        f"CV TEXT:\n{cv_text}"
    )
    result: CVEntities = extraction_llm.invoke(prompt)
    return result.model_dump_json(indent=2)


# MCP SQLite — databáze kandidátů
DB_PATH = os.path.join(os.path.dirname(__file__), "candidates.db")

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS candidates (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    name             TEXT,
    email            TEXT,
    phone            TEXT,
    location         TEXT,
    skills           TEXT,
    languages        TEXT,
    experience_years INTEGER,
    last_position    TEXT,
    education        TEXT,
    summary          TEXT,
    created_at       DATETIME DEFAULT CURRENT_TIMESTAMP
);
"""


async def get_mcp_tools():
    """Connect to MCP SQLite server and return available tools."""
    client = MultiServerMCPClient(
        {
            "sqlite": {
                "command": "mcp-server-sqlite",
                "args": ["--db-path", DB_PATH],
                "transport": "stdio",
            }
        }
    )
    return await client.get_tools()


# cesta k CV souboru — změň dle potřeby
# dostupné soubory v složce cvs/:
#   cv1_jan_novak.txt       — Senior Python Developer
#   cv2_tereza_horakova.txt — Junior Frontend Developer
#   cv3_martin_dvorak.txt   — Data Scientist
#   cv4_lukas_krejci.txt    — DevOps Engineer
#   cv5_petra_novackova.txt — HR Manager
CV_FILE = "cvs/cv3_martin_dovrak.txt"

# True  = zpracuj CV soubor a ulož do databáze
# False = pouze dotaz do databáze (CV se nezpracuje)
PROCESS_CV = True


async def main():
    # MCP tools
    print("Connecting to MCP SQLite server...")
    mcp_tools = await get_mcp_tools()
    print(f"Loaded {len(mcp_tools)} MCP tools: {[t.name for t in mcp_tools]}\n")

    # ensure DB table exists — přímé volání MCP tool bez LLM
    write_query = next(t for t in mcp_tools if t.name == "write_query")
    await write_query.ainvoke({"query": CREATE_TABLE_SQL})
    print("Database initialized.\n")

    # agent
    agent = create_agent(
        llm,
        tools=[extract_cv_entities] + list(mcp_tools),
        system_prompt=(
            "You are a recruitment assistant that processes CVs. "
            "When given a CV text, you MUST: "
            "1) Call extract_cv_entities to parse the text into structured data. "
            "2) Insert the extracted candidate into the candidates table using write_query. "
            "3) Confirm what was saved. "
            "When asked to search or list candidates, query the database using read_query. "
            "Always be concise and factual."
        ),
    )

    # process CV
    if PROCESS_CV:
        cv_path = os.path.join(os.path.dirname(__file__), CV_FILE)
        cv_text = open(cv_path, encoding="utf-8").read()
        print(f"Processing: {CV_FILE}\n")
        print("=== Zpracování CV ===\n")
        res = await agent.ainvoke(
            {"messages": [{"role": "user", "content": f"Process this CV:\n{cv_text}"}]}
        )
        print(f"Agent: {res['messages'][-1].content}\n")

    # query database
    print("=== Dotaz do databáze ===\n")
    res = await agent.ainvoke(
        {"messages": [{"role": "user", "content": "List all candidates with Docker skills in the database."}]}
    )
    print(f"Agent: {res['messages'][-1].content}\n")


if __name__ == "__main__":
    asyncio.run(main())
