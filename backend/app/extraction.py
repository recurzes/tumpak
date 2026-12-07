import json
from decimal import Decimal
from typing import Protocol

from app.config import Settings
from app.domain import Draft, LlmUsage
from app.llm_extractor import OpenRouterExtractor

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
    def extract(self, text: str) -> Draft:
        """Turns invoice text into a draft: JSON text that has not been validated yet."""
        ...


FAKE_USAGE = LlmUsage(model="fake", input_tokens=0, output_tokens=0, cost_usd=Decimal(0))


class FakeExtractor:
    """Answers without any network or cost, whatever the text says."""

    def __init__(self, draft: str = FAKE_DRAFT) -> None:
        self.draft = draft

    def extract(self, text: str) -> Draft:
        return Draft(text=self.draft, usage=FAKE_USAGE)


def get_extractor(settings: Settings) -> Extractor:
    if settings.extractor == "fake":
        return FakeExtractor()
    prices = None
    if settings.llm_input_usd_per_mtok is not None and settings.llm_output_usd_per_mtok is not None:
        prices = (settings.llm_input_usd_per_mtok, settings.llm_output_usd_per_mtok)
    if not settings.openrouter_api_key or not settings.openrouter_model:
        raise ValueError("EXTRACTOR=openrouter needs OPENROUTER_API_KEY and OPENROUTER_MODEL")
    return OpenRouterExtractor(
        settings.openrouter_api_key, settings.openrouter_model, prices=prices
    )
