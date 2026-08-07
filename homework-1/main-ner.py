import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key=os.environ.get("HF_TOKEN"),
)

# ---------------------------------------------------------------------------
# Tool implementations
# ---------------------------------------------------------------------------

def extract_persons(entities: str) -> dict:
    return {"persons": _parse_list(entities)}

def extract_organizations(entities: str) -> dict:
    return {"organizations": _parse_list(entities)}

def extract_locations(entities: str) -> dict:
    return {"locations": _parse_list(entities)}

def extract_dates(entities: str) -> dict:
    return {"dates": _parse_list(entities)}

def _parse_list(value) -> list:
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            pass
        return [v.strip() for v in value.split(",") if v.strip()]
    return []


# ---------------------------------------------------------------------------
# Tool schemas
# ---------------------------------------------------------------------------

tools = [
    {
        "type": "function",
        "function": {
            "name": "extract_persons",
            "description": "Extract all person names (people) mentioned in the text.",
            "parameters": {
                "type": "object",
                "properties": {
                    "entities": {
                        "type": "string",
                        "description": 'A JSON array of person name strings, e.g. ["Alice Smith", "Bob Jones"]',
                    }
                },
                "required": ["entities"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "extract_organizations",
            "description": "Extract all organisation names (companies, agencies, institutions) mentioned in the text.",
            "parameters": {
                "type": "object",
                "properties": {
                    "entities": {
                        "type": "string",
                        "description": 'A JSON array of organisation name strings, e.g. ["OpenAI", "NASA"]',
                    }
                },
                "required": ["entities"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "extract_locations",
            "description": "Extract all location or place names (cities, countries, addresses) mentioned in the text.",
            "parameters": {
                "type": "object",
                "properties": {
                    "entities": {
                        "type": "string",
                        "description": 'A JSON array of location name strings, e.g. ["Paris", "United States"]',
                    }
                },
                "required": ["entities"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "extract_dates",
            "description": "Extract all date or time expressions mentioned in the text.",
            "parameters": {
                "type": "object",
                "properties": {
                    "entities": {
                        "type": "string",
                        "description": 'A JSON array of date/time expression strings, e.g. ["January 5 2024", "next Monday"]',
                    }
                },
                "required": ["entities"],
            },
        },
    },
]

available_functions = {
    "extract_persons": extract_persons,
    "extract_organizations": extract_organizations,
    "extract_locations": extract_locations,
    "extract_dates": extract_dates,
}

# ---------------------------------------------------------------------------
# Agentic loop
# ---------------------------------------------------------------------------

def extract_entities(user_text: str, model: str = "google/gemma-4-31B-it:novita") -> dict:
    messages = [
        {
            "role": "system",
            "content": (
                "You are a Named Entity Recognition assistant."
                "Call the appropriate extraction tools to identify persons, organisation, locations, and dates in the text. "
                "You may call multiple tools for a single text."
            ),
        },
        {"role": "user", "content": user_text},
    ]

    # Turn 1 — model decides which tools to call
    response = client.chat.completions.create(
        model=model, 
        messages=messages, 
        tools=tools, 
        tool_choice="auto"
    )

    response_message = response.choices[0].message
    print("First response:", response_message)

    if not response_message.tool_calls:
        return {"error": "Model did not call any tools.", "raw": response_message.content}

    messages.append(response_message)

    # Execute each tool call and collect results
    entities: dict = {}
    for tc in response_message.tool_calls:
        try:
            args = json.loads(tc.function.arguments)
        except json.JSONDecodeError:
            args = {"entities": tc.function.arguments}

        function_to_call = available_functions.get(tc.function.name)
        function_response = function_to_call(**args) if function_to_call else {}
        entities.update(function_response)

        messages.append({
            "role": "tool",
            "tool_call_id": tc.id,
            "name": tc.function.name,
            "content": json.dumps(function_response),
        })

    # Turn 2 — model summarises the results
    final = client.chat.completions.create(model=model, messages=messages)
    final_message = final.choices[0].message
    print("Second response:", final_message)

    return {"entities": entities, "summary": final_message.content}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    sample_text = (
        "Apple CEO Tim Cook met with French President Emmanuel Macron in Paris "
        "on March 15, 2024 to discuss new investments in Europe. "
        "The meeting was also attended by Google's Sundar Pichai."
    )

    print("=== Input text ===")
    print(sample_text)
    print()

    result = extract_entities(sample_text)

    print()
    print("=== Extracted entities ===")
    for entity_type, values in result.get("entities", {}).items():
        print(f"  {entity_type}: {values}")

    print()
    print("=== Model summary ===")
    print(result.get("summary"))
