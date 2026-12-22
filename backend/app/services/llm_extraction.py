import json
import logging
from dataclasses import dataclass
from typing import Protocol

import httpx
from pydantic import ValidationError

from app.schemas.invoice import InvoiceDataSchema
from app.services.extraction_prompt import build_extraction_prompt

logger = logging.getLogger(__name__)


class LLMExtractionError(Exception):
    pass


class LLMAuthenticationError(LLMExtractionError):
    pass


class LLMRateLimitError(LLMExtractionError):
    pass


class LLMTimeoutError(LLMExtractionError):
    pass


class LLMResponseError(LLMExtractionError):
    pass


@dataclass
class LLMExtractionResult:
    invoice: InvoiceDataSchema
    confidence: dict[str, float]
    provider: str


class InvoiceLLMProvider(Protocol):
    def extract(self, raw_text: str) -> LLMExtractionResult:
        """Extract and validate invoice data from OCR/text source content."""


class OpenAICompatibleProvider:
    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = "https://api.openai.com/v1",
        timeout_seconds: float = 30.0,
        client: httpx.Client | None = None,
    ) -> None:
        if not api_key:
            raise LLMAuthenticationError("LLM API key is not configured")
        if not model:
            raise LLMResponseError("LLM model is not configured")
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.client = client

    def extract(self, raw_text: str) -> LLMExtractionResult:
        if not raw_text or not raw_text.strip():
            raise LLMResponseError("Document text is empty")

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "You are a precise invoice data extraction system."},
                {"role": "user", "content": build_extraction_prompt(raw_text)},
            ],
            "temperature": 0,
            "response_format": {"type": "json_object"},
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

        try:
            client = self.client or httpx.Client(timeout=self.timeout_seconds)
            owns_client = self.client is None
            try:
                response = client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
            finally:
                if owns_client:
                    client.close()
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError("LLM request timed out") from exc
        except httpx.HTTPError as exc:
            raise LLMExtractionError(f"LLM network request failed: {exc}") from exc

        if response.status_code == 401:
            logger.warning("OpenAI-compatible provider returned HTTP 401")
            raise LLMAuthenticationError("LLM authentication failed")
        if response.status_code == 429:
            logger.warning("OpenAI-compatible provider returned HTTP 429")
            raise LLMRateLimitError("LLM rate limit exceeded")
        if response.status_code >= 400:
            logger.warning(
                "OpenAI-compatible provider returned HTTP %s",
                response.status_code,
            )
            raise LLMExtractionError(f"LLM provider returned HTTP {response.status_code}")

        try:
            response_json = response.json()
            content = response_json["choices"][0]["message"]["content"]
            parsed = json.loads(content)
        except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
            logger.warning(
                "OpenAI-compatible provider returned malformed or invalid JSON"
            )
            raise LLMResponseError("LLM returned malformed or invalid JSON") from exc

        confidence: dict[str, float] = {}
        if isinstance(parsed, dict):
            raw_confidence = parsed.pop("confidence", None)
            if isinstance(raw_confidence, dict):
                confidence = {
                    str(name): float(score)
                    for name, score in raw_confidence.items()
                    if isinstance(score, (int, float)) and 0 <= float(score) <= 1
                }

        try:
            invoice = InvoiceDataSchema.model_validate(parsed)
        except ValidationError as exc:
            logger.warning(
                "OpenAI-compatible provider response failed invoice validation"
            )
            raise LLMResponseError("LLM response failed invoice validation") from exc

        return LLMExtractionResult(invoice=invoice, confidence=confidence, provider="openai-compatible")


class GeminiProvider:
    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        timeout_seconds: float = 30.0,
        client: httpx.Client | None = None,
    ) -> None:
        if not api_key:
            raise LLMAuthenticationError("LLM API key is not configured")
        if not model:
            raise LLMResponseError("LLM model is not configured")
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/").removesuffix("/openai")
        self.timeout_seconds = timeout_seconds
        self.client = client

    def extract(self, raw_text: str) -> LLMExtractionResult:
        if not raw_text or not raw_text.strip():
            raise LLMResponseError("Document text is empty")

        payload = {
            "contents": [{"role": "user", "parts": [{"text": build_extraction_prompt(raw_text)}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
        }

        try:
            client = self.client or httpx.Client(timeout=self.timeout_seconds)
            owns_client = self.client is None
            try:
                response = client.post(
                    f"{self.base_url}/models/{self.model}:generateContent",
                    headers={
                        "Content-Type": "application/json",
                        "x-goog-api-key": self.api_key,
                    },
                    json=payload,
                )
            finally:
                if owns_client:
                    client.close()
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError("LLM request timed out") from exc
        except httpx.HTTPError as exc:
            raise LLMExtractionError(f"LLM network request failed: {exc}") from exc

        if response.status_code in {401, 403}:
            logger.warning(
                "Gemini provider returned HTTP %s",
                response.status_code,
            )
            raise LLMAuthenticationError("LLM authentication failed")
        if response.status_code == 429:
            logger.warning("Gemini provider returned HTTP 429")
            raise LLMRateLimitError("LLM rate limit exceeded")
        if response.status_code >= 400:
            logger.warning(
                "Gemini provider returned HTTP %s",
                response.status_code,
            )
            raise LLMExtractionError(f"LLM provider returned HTTP {response.status_code}")

        try:
            response_json = response.json()
            content = response_json["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(content)
        except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
            logger.warning("Gemini provider returned malformed or invalid JSON")
            raise LLMResponseError("LLM returned malformed or invalid JSON") from exc

        confidence: dict[str, float] = {}
        if isinstance(parsed, dict):
            raw_confidence = parsed.pop("confidence", None)
            if isinstance(raw_confidence, dict):
                confidence = {
                    str(name): float(score)
                    for name, score in raw_confidence.items()
                    if isinstance(score, (int, float)) and 0 <= float(score) <= 1
                }

        try:
            invoice = InvoiceDataSchema.model_validate(parsed)
        except ValidationError as exc:
            logger.warning("Gemini provider response failed invoice validation")
            raise LLMResponseError("LLM response failed invoice validation") from exc

        return LLMExtractionResult(invoice=invoice, confidence=confidence, provider="gemini")


def extract_with_provider(provider: InvoiceLLMProvider, raw_text: str) -> LLMExtractionResult:
    if not raw_text or not raw_text.strip():
        raise LLMResponseError("Document text is empty")
    return provider.extract(raw_text)


def create_provider(settings) -> InvoiceLLMProvider | None:
    provider_name = getattr(settings, "extraction_provider", "local").lower().strip()
    if provider_name in {"", "local", "none", "disabled"}:
        return None
    if provider_name not in {"openai-compatible", "gemini"}:
        return None

    try:
        api_key = getattr(settings, "extraction_api_key", "")
        model = getattr(settings, "extraction_model", "")
        timeout_seconds = getattr(settings, "extraction_timeout_seconds", 30.0)
        if provider_name == "gemini":
            base_url = getattr(settings, "extraction_base_url", "https://generativelanguage.googleapis.com/v1beta")
            if not api_key:
                logger.warning("Gemini provider is disabled: extraction_api_key is not configured")
                return None
            if not model:
                logger.warning("Gemini provider is disabled: extraction_model is not configured")
                return None
            return GeminiProvider(
                api_key=api_key,
                model=model,
                base_url=base_url,
                timeout_seconds=timeout_seconds,
            )

        if not api_key:
            logger.warning(
                "OpenAI-compatible provider is disabled: extraction_api_key is not configured"
            )
            return None
        if not model:
            logger.warning(
                "OpenAI-compatible provider is disabled: extraction_model is not configured"
            )
            return None
        return OpenAICompatibleProvider(
            api_key=api_key,
            model=model,
            base_url=getattr(settings, "extraction_base_url", "https://api.openai.com/v1"),
            timeout_seconds=timeout_seconds,
        )
    except LLMExtractionError as exc:
        logger.warning(
            "LLM provider %s could not be initialized: %s",
            provider_name,
            str(exc),
        )
        return None
