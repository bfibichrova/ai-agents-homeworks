# homework-2 — NER Agent with SQLite

LangFlow agent that queries a SQLite database and extracts named entities (persons, organizations, locations) from the results.

## Architecture

```
ChatInput → Agent → ChatOutput
               ↑
        SQL Database tool  (SQLite news.db)
        NER Extractor tool (HuggingFace dslim/bert-base-NER)
```

## Setup

### 1. Create the database

```bash
python create_db.py
```

This creates `news.db` with 8 sample news documents. Copy it into the LangFlow container:

```bash
docker cp news.db my_langflow:/app/langflow/news.db
```

### 2. Import the flow

In LangFlow UI (`http://localhost:7860`):
- Click **New Flow → Import** and select `homework-2.json`

### 3. Configure credentials

In the flow set:
- **Agent → Language Model**: choose a provider (e.g. OpenRouter free tier — `google/gemma-4-31b-it:free`) and paste your API key
- **NER Extractor → HuggingFace API Token**: paste your HuggingFace token (free at huggingface.co)
- **SQL Database → Database URL**: `sqlite:////app/langflow/news.db`

### 4. Run

Send a message like:

> *Find all documents about technology and extract named entities*

The agent will:
1. Query the SQLite database using SQL
2. Extract named entities from the results using HuggingFace NER
3. Return a structured answer
