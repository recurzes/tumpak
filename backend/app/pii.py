import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

# A phone label is the only safe signal for unusual formats and for OCR damage, such as `+63`
# being read as `463`. The number may not run into a decimal or thousands part.
LABELLED_PHONE = re.compile(
    r"(?P<label>\b(?:tel(?:ephone)?|phone|mobile|cell(?:phone)?|fax|contact|viber)"
    r"(?:\s*(?:nos?|number|#))?[\s:#.]*)"
    r"\+?\(?\d(?:[ ().-]?\d){5,}(?![.,]?\d)",
    re.IGNORECASE,
)

# Only single spaces and hyphens may separate the groups, so table columns never join into a
# number, and the lookarounds reject digits that belong to an amount or a code like `INV-0917...`.
# OCR can also read a space as a dot, which is only safe to allow after `+63`: a bare dotted number
# could be a unit price such as 63917123.4567.
PHONE = re.compile(
    r"(?<![\w.,-])"
    r"(?:"
    r"\+63[ .-]?\(?\d{1,3}\)?[ .-]?\d{3,4}[ .-]?\d{4}"  # +63 917 123 4567, +63 2 8123 4567
    r"|(?:63[ -]?|\(?0)9\d{2}\)?[ -]?\d{3}[ -]?\d{4}"  # 0917 123 4567, 639171234567
    r"|\(0\d{1,3}\)[ -]?\d{3,4}[ -]?\d{4}"  # (02) 8123 4567, (082) 221-1234
    r")"
    r"(?![.,-]?\d)"
)

# A phone-shaped number after one of these is an invoice number or an amount, not a phone.
NOT_A_PHONE_CONTEXT = re.compile(
    r"(?:\b(?:invoice|inv|p\.?o\.?|purchase order|receipt|ref(?:erence)?|account|acct|tin|sku"
    r"|total|subtotal|amount|balance|due|price|tax|vat|php)|[₱$])"
    r"\s*(?:no\.?|number|#|\d+(?:\.\d+)?%)?\s*[:#.-]?\s*$",
    re.IGNORECASE,
)
CONTEXT_CHARS = 40


def _replace_phone(match: re.Match[str]) -> str:
    if not match.group().startswith("+"):
        before = match.string[max(match.start() - CONTEXT_CHARS, 0) : match.start()]
        if NOT_A_PHONE_CONTEXT.search(before):
            return match.group()
    return "[PHONE]"


def strip_pii(text: str) -> str:
    """Removes emails and phone numbers. Names, addresses and tax IDs are out of scope."""
    text = EMAIL.sub("[EMAIL]", text)
    text = LABELLED_PHONE.sub(r"\g<label>[PHONE]", text)
    return PHONE.sub(_replace_phone, text)
