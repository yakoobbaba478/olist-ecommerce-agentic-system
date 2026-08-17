import os

from dotenv import load_dotenv


load_dotenv()


DASHSCOPE_API_KEY = os.getenv(
    "DASHSCOPE_API_KEY"
)

DASHSCOPE_BASE_URL = os.getenv(
    "DASHSCOPE_BASE_URL"
)

QWEN_MODEL = os.getenv(
    "QWEN_MODEL",
    "qwen3.8-max",
)


if not DASHSCOPE_API_KEY:
    raise RuntimeError(
        "DASHSCOPE_API_KEY is not configured."
    )


if not DASHSCOPE_BASE_URL:
    raise RuntimeError(
        "DASHSCOPE_BASE_URL is not configured."
    )