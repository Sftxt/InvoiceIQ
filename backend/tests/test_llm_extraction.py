import json

import httpx
import pytest

from app.services.llm_extraction import (
    LLMAuthenticationError,
    LLMRateLimitError,
    LLMResponseError,
    LLMTimeoutError,
    GeminiProvider,
    OpenAICompatibleProvider,
    extract_with_provider,
)


def test_successful_llm_extraction_with_multiple_lines() -> None:
    content = json.dumps({
        "invoice_number": "INV-501",
        "invoice_date": "2026-11-28",
        "due_date": "2026-12-28",
        "supplier_name": "Example Supplier",
        "supplier_address": "10 Market Street",
        "supplier_email": "billing@example.com",
        "customer_name": "Example Customer",
        "customer_address": "20 High Street",
        "subtotal": "90.00",
        "tax": "18.00",
        "discount": "8.00",
        "total": "100.00",
        "currency": "USD",
        "payment_terms": "Net 30",
        "line_items": [{
            "description": "Consulting",
            "quantity": 2,
            "unit_price": "45.00",
            "tax_rate": "20.00",
            "amount": "90.00",
        }],
        "confidence": {"invoice_number": 0.92},
    })

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://llm.example/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-key"
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = OpenAICompatibleProvider("test-key", "test-model", "https://llm.example/v1", client=client)

    result = provider.extract("Invoice INV-501\nTotal 100 USD")

    assert result.invoice.invoice_number == "INV-501"
    assert result.invoice.due_date.isoformat() == "2026-12-28"
    assert result.invoice.total == 100
    assert len(result.invoice.line_items) == 1
    assert result.confidence["invoice_number"] == 0.92


def test_missing_invoice_fields_preserve_nulls() -> None:
    content = json.dumps({"invoice_number": None, "line_items": []})

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    provider = OpenAICompatibleProvider(
        "test-key", "test-model", client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    result = provider.extract("Receipt text")

    assert result.invoice.invoice_number is None
    assert result.invoice.line_items == []


@pytest.mark.parametrize("content", ["not-json", '{"invoice_number":'])
def test_malformed_llm_json_is_rejected(content: str) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    provider = OpenAICompatibleProvider(
        "test-key", "test-model", client=httpx.Client(transport=httpx.MockTransport(handler))
    )

    with pytest.raises(LLMResponseError):
        provider.extract("Invoice text")


def test_invalid_pydantic_response_is_rejected() -> None:
    content = json.dumps({"currency": "NOPE", "total": -1})

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    provider = OpenAICompatibleProvider(
        "test-key", "test-model", client=httpx.Client(transport=httpx.MockTransport(handler))
    )

    with pytest.raises(LLMResponseError):
        provider.extract("Invoice text")


@pytest.mark.parametrize(("status_code", "error_type"), [(401, LLMAuthenticationError), (429, LLMRateLimitError)])
def test_llm_http_errors(status_code: int, error_type: type[Exception]) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json={"error": "provider error"})

    provider = OpenAICompatibleProvider(
        "test-key", "test-model", client=httpx.Client(transport=httpx.MockTransport(handler))
    )

    with pytest.raises(error_type):
        provider.extract("Invoice text")


def test_llm_timeout_is_translated() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    provider = OpenAICompatibleProvider(
        "test-key", "test-model", timeout_seconds=1,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    with pytest.raises(LLMTimeoutError):
        provider.extract("Invoice text")


def test_native_gemini_extraction() -> None:
    content = json.dumps({
        "invoice_number": "INV-GEMINI",
        "invoice_date": "2026-11-29",
        "currency": "USD",
        "line_items": [],
    })

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url).startswith("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent")
        assert request.headers["x-goog-api-key"] == "test-key"
        assert "key" not in request.url.params
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": content}]}}]})

    provider = GeminiProvider(
        "test-key", "gemini-2.5-flash", client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    result = provider.extract("Invoice INV-GEMINI dated 2026-11-29 USD")

    assert result.invoice.invoice_number == "INV-GEMINI"
    assert result.invoice.invoice_date.isoformat() == "2026-11-29"
    assert result.provider == "gemini"


def test_empty_text_does_not_call_provider() -> None:
    class RecordingProvider:
        called = False

        def extract(self, raw_text: str):
            self.called = True
            raise AssertionError("provider should not be called")

    provider = RecordingProvider()

    with pytest.raises(LLMResponseError):
        extract_with_provider(provider, "   ")

    assert provider.called is False
