"""Provider-agnostic LLM factory."""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel

from src.config import Settings


def create_llm(settings: Settings) -> BaseChatModel:
    if settings.mock_llm:
        from src.llm.mock import MockChatModel

        return MockChatModel()

    provider = settings.llm_provider
    common = {
        "model": settings.llm_model,
        "temperature": settings.llm_temperature,
        "timeout": settings.llm_timeout_seconds,
    }

    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(api_key=settings.openai_api_key, **common)
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(api_key=settings.anthropic_api_key, **common)
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(google_api_key=settings.gemini_api_key, **common)
    if provider == "grok":
        from langchain_xai import ChatXAI

        return ChatXAI(xai_api_key=settings.grok_api_key, **common)
    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(base_url=settings.ollama_base_url, **common)

    raise ValueError(f"Unsupported LLM_PROVIDER: {provider}")
