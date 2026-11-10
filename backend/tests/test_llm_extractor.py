import json
import logging
from decimal import Decimal

import anthropic
import httpx2
import openai
import pytest

from app.extraction import FAKE_DRAFT
from app.extraction_validation import validate_extraction
from app.llm_extractor import AnthropicExtractor, ExtractionError, OpenAIExtractor

SECRET_TEXT = "Invoice INV-SECRET-77 from Lihim Trading, total 123,456.78"
TEXT_WITH_CONTACTS = f"{SECRET_TEXT}, juan@lihim.example, 0917 123 4567"


def anthropic_body(text=FAKE_DRAFT, stop_reason="end_turn"):
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-5",
        "content": [{"type": "text", "text": text}],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


def openai_body(text=FAKE_DRAFT, finish_reason="stop"):
    return {
        "id": "chatcmpl-1",
        "object": "chat.completion",
        "created": 0,
        "model": "test-model",
        "choices": [
            {
                "index": 0,
                "finish_reason": finish_reason,
                "message": {"role": "assistant", "content": text},
            }
        ],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
    }


def make_anthropic(handler):
    transport = httpx2.MockTransport(handler)
    client = anthropic.DefaultHttpxClient(transport=transport)
    return AnthropicExtractor("test-key", "claude-opus-5-5", http_client=client)


def make_openai(handler):
    client = openai.DefaultHttpxClient(transport=httpx2.MockTransport(handler))
    return OpenAIExtractor("test-key", "test-model", http_client=client)


PROVIDERS = [(make_anthropic, anthropic_body), (make_openai, openai_body)]


@pytest.mark.parametrize(("make", "body"), PROVIDERS)
def test_returns_a_draft_that_passes_validation(make, body):
    extractor = make(lambda request: httpx2.Response(200, json=body()))

    assert validate_extraction(extractor.extract(SECRET_TEXT).text).invoice is not None


@pytest.mark.parametrize(("make", "body"), PROVIDERS)
def test_contact_details_never_reach_the_provider_but_values_do(make, body):
    sent = []

    def handler(request):
        sent.append(request.content.decode())
        return httpx2.Response(200, json=body())

    make(handler).extract(TEXT_WITH_CONTACTS)

    assert "juan@lihim.example" not in sent[0]
    assert "0917 123 4567" not in sent[0]
    assert "123,456.78" in sent[0]


def test_anthropic_request_carries_the_invoice_schema_and_the_refusal_fallback():
    sent = []

    def handler(request):
        sent.append(request)
        return httpx2.Response(200, json=anthropic_body())

    make_anthropic(handler).extract(SECRET_TEXT)

    body = json.loads(sent[0].content)
    assert body["output_config"]["format"]["schema"]["required"][0] == "invoice_number"
    assert body["fallbacks"] == "default"
    assert "server-side-fallback-2026-07-01" in sent[0].headers["anthropic-beta"]


def test_openai_request_carries_the_invoice_schema():
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        return httpx2.Response(200, json=openai_body())

    make_openai(handler).extract(SECRET_TEXT)

    assert sent[0]["response_format"]["json_schema"]["strict"] is True


@pytest.mark.parametrize(("make", "body"), PROVIDERS)
def test_timeout_is_retried_exactly_once_then_fails(make, body):
    calls = []

    def handler(request):
        calls.append(request)
        raise httpx2.ReadTimeout("timed out", request=request)

    with pytest.raises(ExtractionError):
        make(handler).extract(SECRET_TEXT)

    assert len(calls) == 2


@pytest.mark.parametrize(("make", "body"), PROVIDERS)
def test_second_attempt_can_succeed(make, body):
    responses = [httpx2.Response(500, json={}), httpx2.Response(200, json=body())]

    extractor = make(lambda request: responses.pop(0))

    assert extractor.extract(SECRET_TEXT).text == FAKE_DRAFT


@pytest.mark.parametrize(
    ("make", "response_body"),
    [
        (make_anthropic, anthropic_body(stop_reason="refusal")),
        (make_anthropic, anthropic_body(stop_reason="max_tokens")),
        (make_openai, openai_body(finish_reason="length")),
        (make_openai, openai_body(text=None, finish_reason="content_filter")),
    ],
)
def test_unfinished_answer_is_an_error_rather_than_a_draft(make, response_body):
    extractor = make(lambda request: httpx2.Response(200, json=response_body))

    with pytest.raises(ExtractionError) as failure:
        extractor.extract(SECRET_TEXT)

    # The provider still billed for the answer, so the error carries what it cost.
    assert failure.value.usage.output_tokens == 1


@pytest.mark.parametrize(
    ("make", "body", "tokens"),
    [
        (make_anthropic, anthropic_body, {"input_tokens": 3_000, "output_tokens": 2_000}),
        (
            make_openai,
            openai_body,
            {"prompt_tokens": 3_000, "completion_tokens": 2_000, "total_tokens": 5_000},
        ),
    ],
)
def test_usage_is_read_from_the_response_and_priced(make, body, tokens):
    response = {**body(), "usage": tokens}
    extractor = make(lambda request: httpx2.Response(200, json=response))
    extractor.prices = (Decimal(5), Decimal(25))

    used = extractor.extract(SECRET_TEXT).usage

    assert (used.model, used.input_tokens, used.output_tokens) == (response["model"], 3_000, 2_000)
    assert used.cost_usd == Decimal("0.065")


@pytest.mark.parametrize(("make", "body"), PROVIDERS)
def test_invoice_text_is_never_logged_or_put_in_the_error(make, body, caplog):
    caplog.set_level(logging.DEBUG)

    def handler(request):
        return httpx2.Response(400, json={"error": {"message": "bad", "type": "invalid_request"}})

    with pytest.raises(ExtractionError) as failure:
        make(handler).extract(SECRET_TEXT)
    make(lambda request: httpx2.Response(200, json=body())).extract(SECRET_TEXT)

    for secret in ["INV-SECRET-77", "Lihim", "123,456.78"]:
        assert secret not in caplog.text
        assert secret not in str(failure.value)
    assert failure.value.__cause__ is None
