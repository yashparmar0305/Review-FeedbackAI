"""Identify mobile phone listings in the catalog and shopping results."""

import re

MOBILE_CATEGORY = "Mobile phone"

_OTHER_PRODUCT = re.compile(
    r"\b(?:laptops?|notebooks?|tablets?|ipad|macbook|chromebook|desktop|monitor|"
    r"smartwatch|watch|earbuds?|earphones?|headphones?|charger|charging cable|cable|"
    r"adapter|adaptor|power bank|case|cover|screen protector|tempered glass|"
    r"stylus|phone holder|phone stand|mount|replacement screen|replacement battery|"
    r"landline|cordless phone|accessories|accessory|pavilion|thinkpad|inspiron|"
    r"vivobook|ideapad|airpods|galaxy tab)\b",
    re.IGNORECASE,
)
_MOBILE_CATEGORY = re.compile(
    r"^(?:mobile(?: phones?)?|smartphones?|cell(?:ular)? phones?|phones?)$",
    re.IGNORECASE,
)
_PHONE_NAME = re.compile(
    r"\b(?:iphone|smartphone|mobile phone|cell phone|nothing phone)\b|"
    r"\bgalaxy\s+(?:[a-z]+\s+)?(?:[samfg]\s*\d|note\s*\d|z\s*(?:fold|flip))|"
    r"\bpixel\s+\d|\b(?:oneplus|realme|poco|infinix|tecno|iqoo)\s+[a-z]*\s*\d|"
    r"\b(?:redmi|vivo|oppo|motorola|moto|nokia|honor)\s+(?:[a-z]+\s*)?\d",
    re.IGNORECASE,
)


def is_mobile_phone(name: str | None, category: str | None = None) -> bool:
    title = (name or "").strip()
    kind = (category or "").strip()
    if not title or _OTHER_PRODUCT.search(title) or _OTHER_PRODUCT.search(kind):
        return False
    return bool(_MOBILE_CATEGORY.fullmatch(kind) or _PHONE_NAME.search(title))


def is_mobile_product(product) -> bool:
    return is_mobile_phone(product.name, product.category)
