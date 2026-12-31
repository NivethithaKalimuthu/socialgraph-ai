"""Offline URL heuristics. Links are never fetched."""
import ipaddress
from urllib.parse import urlsplit

from ..ml_engine.features import URL_RE

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly", "cutt.ly", "rb.gy"}
RISKY_TLDS = {"zip", "mov", "xyz", "top", "click", "tk", "ml", "gq", "cf", "work", "icu"}
BRANDS = {"paypal": "paypal.com", "amazon": "amazon.com", "google": "google.com", "apple": "apple.com",
          "microsoft": "microsoft.com", "netflix": "netflix.com", "facebook": "facebook.com",
          "instagram": "instagram.com", "sbi": "sbi.co.in", "hdfc": "hdfcbank.com"}


def extract_urls(text: str) -> list[str]:
    return [u.rstrip(".,!?;:)]}") for u in URL_RE.findall(text)]


def analyse_url(url: str) -> dict:
    try:
        parts = urlsplit(url if "://" in url else "http://" + url)
        host = (parts.hostname or "").lower()
    except ValueError:
        return {"url": url, "host": "", "score": 0.5, "reasons": ["malformed URL"]}
    reasons = []
    try:
        ipaddress.ip_address(host)
        reasons.append("raw IP address instead of a domain")
    except ValueError:
        pass
    if host in SHORTENERS:
        reasons.append("link shortener hides the destination")
    if "xn--" in host:
        reasons.append("punycode domain (possible look-alike)")
    if "@" in parts.netloc:
        reasons.append("'@' in the address obscures the real host")
    if host.rsplit(".", 1)[-1] in RISKY_TLDS:
        reasons.append("top-level domain frequently abused")
    for brand, real in BRANDS.items():
        if brand in host.replace("0", "o").replace("1", "l") and host != real and not host.endswith("." + real):
            reasons.append(f"mentions '{brand}' but is not {real}")
    if host.count("-") >= 2 or host.count(".") >= 4:
        reasons.append("unusually complex hostname")
    return {"url": url, "host": host, "score": min(1.0, 0.35 * len(reasons)), "reasons": reasons}
