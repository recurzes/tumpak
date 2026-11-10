from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import Settings
from app.extraction import FakeExtractor, get_extractor
from app.extraction_validation import validate_extraction
from app.llm_extractor import AnthropicExtractor, OpenAIExtractor
from app.main import app


def test_app_runs_with_the_fake_extractor_selected():
    response = TestClient(app).get("/healthz")

    assert response.status_code == 200
    assert isinstance(app.state.extractor, FakeExtractor)


def test_fake_is_the_default_so_nothing_leaves_by_accident(monkeypatch):
    monkeypatch.delenv("EXTRACTOR", raising=False)

    assert isinstance(get_extractor(Settings()), FakeExtractor)


def test_fake_extractor_default_draft_passes_validation():
    result = validate_extraction(FakeExtractor().extract("any text").text)

    assert result.invoice is not None


def test_fake_extractor_returns_the_draft_it_was_given():
    assert FakeExtractor(draft="not json").extract("any text").text == "not json"


def test_configured_prices_reach_the_real_extractor():
    settings = Settings(
        extractor="anthropic",
        anthropic_api_key="key",
        llm_input_usd_per_mtok="5",
        llm_output_usd_per_mtok="25",
    )

    assert get_extractor(settings).prices == (Decimal(5), Decimal(25))


def test_switch_selects_each_real_extractor():
    anthropic_settings = Settings(extractor="anthropic", anthropic_api_key="key")
    openai_settings = Settings(extractor="openai", openai_api_key="key", openai_model="model")

    assert isinstance(get_extractor(anthropic_settings), AnthropicExtractor)
    assert isinstance(get_extractor(openai_settings), OpenAIExtractor)


@pytest.mark.parametrize(
    "settings",
    [
        {"extractor": "anthropic", "anthropic_api_key": None},
        {"extractor": "openai", "openai_api_key": None, "openai_model": "model"},
        {"extractor": "openai", "openai_api_key": "key", "openai_model": None},
    ],
)
def test_real_extractor_without_credentials_fails_at_startup(settings):
    with pytest.raises(ValueError, match="needs"):
        get_extractor(Settings(**settings))


def test_unknown_extractor_is_rejected():
    with pytest.raises(ValidationError):
        Settings(extractor="chatgpt")
