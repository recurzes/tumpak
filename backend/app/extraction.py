import json
from typing import Protocol

from app.config import Settings
from app.llm_extractor import AnthropicExtractor, OpenAIExtractor

FAKE_DRAFT = json.dumps(
    {
        "invoice_number": "INV-FAKE-0001",
        "vendor_name": "Bagong Araw Trading",
        "po_number": "PO-2026-0001",
        "invoice_date": "2026-01-15",
        "lines": [
            {
                "sku": "SKU-1001",
                "description": "Portland cement 40kg",
                "quantity": "10",
                "unit_price": "100.0000",
                "amount": "1000.00",
            }
        ],
        "subtotal": "1000.00",
        "tax": "120.00",
        "total": "1120.00",
    }
)


class Extractor(Protocol):
    def extract(self, text: str) -> str:
        """Turns invoice text into a draft: JSON text that has not been validated yet."""
        ...


class FakeExtractor:
    """Answers without any network or cost, whatever the text says."""

    def __init__(self, draft: str = FAKE_DRAFT) -> None:
        self.draft = draft

    def extract(self, text: str) -> str:
        return self.draft


def get_extractor(settings: Settings) -> Extractor:
    if settings.extractor == "fake":
        return FakeExtractor()
    if settings.extractor == "anthropic":
        if not settings.anthropic_api_key:
            raise ValueError("EXTRACTOR=anthropic needs ANTHROPIC_API_KEY")
        return AnthropicExtractor(settings.anthropic_api_key, settings.anthropic_model)
    if not settings.openai_api_key or not settings.openai_model:
        raise ValueError("EXTRACTOR=openai needs OPENAI_API_KEY and OPENAI_MODEL")
    return OpenAIExtractor(settings.openai_api_key, settings.openai_model)
