from openai import OpenAI

from .config import (
    DASHSCOPE_API_KEY,
    DASHSCOPE_BASE_URL,
    QWEN_MODEL,
)


client = OpenAI(
    api_key=DASHSCOPE_API_KEY,
    base_url=DASHSCOPE_BASE_URL,
)


ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {
            "type": "string",
            "description": (
                "A concise human-readable answer "
                "to the user's question."
            ),
        },
        "explanation": {
            "type": "string",
            "description": (
                "Brief explanation of how "
                "the answer was determined."
            ),
        },
        "statistics": {
            "type": "object",
            "description": (
                "Exact statistics derived "
                "from the database."
            ),
            "additionalProperties": True,
        },
        "caveats": {
            "type": "array",
            "description": (
                "Important limitations, assumptions, "
                "or qualifications."
            ),
            "items": {
                "type": "string"
            },
        },
    },
    "required": [
        "answer",
        "explanation",
        "statistics",
        "caveats",
    ],
    "additionalProperties": False,
}


def chat(
    messages,
    tools=None,
    tool_choice=None,
    temperature=0,
    response_schema=None,
):
    """
    Send a chat-style request to the configured LLM client.

    Args:
        messages (list): A list of message dicts as the chat history.
        tools (list|None): Optional tool definitions to expose to the model.
        tool_choice (str|None): Optional tool selection hint.
        temperature (float): Sampling temperature for the model.
        response_schema (dict|None): Optional JSON schema to enforce structured responses.

    Returns:
        openai-like response object: The raw response returned by the client (contains choices, messages, etc.).
    """

    kwargs = {
        "model": QWEN_MODEL,
        "messages": messages,
        "temperature": temperature,
    }

    if tools is not None:
        kwargs["tools"] = tools

    if tool_choice is not None:
        kwargs["tool_choice"] = tool_choice

    kwargs["extra_body"] = {
        "enable_thinking": False
    }

    if response_schema is not None:

        kwargs["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": "olist_answer",
                "description": (
                    "Structured Olist analytics answer"
                ),
                "schema": response_schema,
                "strict": True,
            },
        }

    return client.chat.completions.create(
        **kwargs
    )