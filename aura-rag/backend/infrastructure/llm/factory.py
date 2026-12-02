from core.config import settings
from domain.interfaces.llm_provider import ILLMProvider
from infrastructure.llm.anthropic_client import AnthropicLLMProvider
from infrastructure.llm.gemini_client import GeminiLLMProvider
from infrastructure.llm.mock_client import MockLLMProvider
from infrastructure.llm.ollama_client import OllamaLLMProvider
from infrastructure.llm.openai_client import OpenAILLMProvider


def get_llm_provider() -> ILLMProvider:
    provider = settings.DEFAULT_LLM_PROVIDER.lower()
    if provider == "openai" and settings.OPENAI_API_KEY:
        return OpenAILLMProvider(settings.OPENAI_API_KEY, settings.DEFAULT_LLM_MODEL or "gpt-4o-mini")
    if provider == "claude" and settings.ANTHROPIC_API_KEY:
        return AnthropicLLMProvider(settings.ANTHROPIC_API_KEY, settings.DEFAULT_LLM_MODEL or "claude-3-5-sonnet-latest")
    if provider == "gemini" and settings.GEMINI_API_KEY:
        return GeminiLLMProvider(settings.GEMINI_API_KEY, settings.DEFAULT_LLM_MODEL or "gemini-1.5-pro")
    if provider == "ollama":
        return OllamaLLMProvider(model=settings.DEFAULT_LLM_MODEL or "llama3.1")
    return MockLLMProvider()
