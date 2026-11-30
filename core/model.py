"""
core/model.py — Provider-agnostic LLM factory.

Switch providers by setting env vars:
    LLM_PROVIDER=groq | gemini | openai
    LLM_MODEL=<model-name>   (optional — falls back to provider default)
    VERDICT_THINKING_BUDGET=<tokens>  (Gemini verdict calls only; 0 leaves thinking off)

No code changes needed anywhere else to swap models.
Settings live in core.settings. This module only builds chat and embedding clients.
"""

from core.settings import get_config, get_default_org_id


# ---------------------------------------------------------------------------
# Provider config
# ---------------------------------------------------------------------------
LLM_PROVIDER: str = get_config("LLM_PROVIDER", "gemini")
LLM_MODEL: str | None = get_config("LLM_MODEL")  # None → use provider default

_PROVIDER_DEFAULTS: dict[str, str] = {
    "groq": "llama-3.1-8b-instant",
    "gemini": "gemini-3.5-flash-lite",
    "openai": "gpt-4o-mini",
}


# ---------------------------------------------------------------------------
# Public factory functions
# ---------------------------------------------------------------------------

def verdict_thinking_budget() -> int | None:
    """Token cap for a Gemini verdict. Extraction and search rewrites do not use it."""
    raw = get_config("VERDICT_THINKING_BUDGET", "1024").strip()
    if raw.lower() in {"", "0", "off", "none"}:
        return None
    try:
        value = int(raw)
    except ValueError:
        return None
    return value if value > 0 else None


def get_llm(temperature: float = 0.0, thinking_budget: int | None = None):
    """
    Return a LangChain chat model for the configured provider.

    Usage:
        llm = get_llm(temperature=0.0)
        structured = llm.with_structured_output(MySchema)
    """
    model_name = LLM_MODEL or _PROVIDER_DEFAULTS.get(LLM_PROVIDER)

    if LLM_PROVIDER == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            api_key=get_config("GROQ_API_KEY"),
            model=model_name,
            temperature=temperature,
        )

    elif LLM_PROVIDER == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        gemini_kwargs = {}
        if thinking_budget is not None:
            gemini_kwargs["thinking_budget"] = thinking_budget
        return ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=get_config("GOOGLE_API_KEY"),
            temperature=temperature,
            **gemini_kwargs,
        )

    elif LLM_PROVIDER == "openai":
        try:
            from langchain_openai import ChatOpenAI
        except ImportError as exc:
            raise ImportError(
                "langchain-openai is not installed. "
                "Run: pip install langchain-openai"
            ) from exc
        return ChatOpenAI(
            api_key=get_config("OPENAI_API_KEY"),
            model=model_name,
            temperature=temperature,
        )

    else:
        raise ValueError(
            f"Unknown LLM_PROVIDER='{LLM_PROVIDER}'. "
            "Set LLM_PROVIDER to one of: groq, gemini, openai"
        )


def get_embedding_model():
    """
    Return the embedding model.
    Currently fixed to Cohere — swap provider here without touching other files.
    """
    from langchain_cohere import CohereEmbeddings
    return CohereEmbeddings(
        model="embed-english-v3.0",
        cohere_api_key=get_config("COHERE_API_KEY"),
        user_agent="langchain",
    )


# ---------------------------------------------------------------------------
# Pre-built structured-output model instances
# Imported by pipeline nodes — temperatures differ per role.
# ---------------------------------------------------------------------------
from core.state import (  # noqa: E402
    ExtractedClauses,
    query as QuerySchema,
    ClauseComplianceResult,
    MicroBatchComplianceResult,
    MicroBatchLLMResult,
)

class _LazyStructuredModel:
    """Build one structured client on first use.

    Importing the pipeline does not open a provider connection. Nodes still
    call these objects by name, so tests can replace the object on the node.
    """

    def __init__(self, temperature: float, schema, method: str | None = None, *, verdict_thinking: bool = False):
        self._temperature = temperature
        self._schema = schema
        self._method = method
        self._verdict_thinking = verdict_thinking
        self._model = None

    def _resolve(self):
        if self._model is None:
            budget = verdict_thinking_budget() if self._verdict_thinking else None
            llm = get_llm(temperature=self._temperature, thinking_budget=budget)
            if self._method is None:
                self._model = llm.with_structured_output(self._schema)
            else:
                self._model = llm.with_structured_output(self._schema, method=self._method)
        return self._model

    def __getattr__(self, name: str):
        return getattr(self._resolve(), name)


compliance_model = _LazyStructuredModel(0.0, ClauseComplianceResult, verdict_thinking=True)
query_generator_llm = _LazyStructuredModel(0.3, QuerySchema)
extract_clause_llm = _LazyStructuredModel(0.0, ExtractedClauses)
micro_batch_compliance_model = _LazyStructuredModel(
    0.0, MicroBatchLLMResult, method="json_mode", verdict_thinking=True
)
