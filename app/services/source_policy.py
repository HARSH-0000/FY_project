"""Topic-aware official-source policy for IRIUM research retrieval.

This module selects likely primary-source domains. Domain selection is a retrieval
hint, not a claim that a returned page is authoritative or supports a claim.
"""
from typing import List
import re
from urllib.parse import urlparse

OFFICIAL_DOMAINS = {
    "rbi": ["rbi.org.in"],
    "repo rate": ["rbi.org.in"],
    "monetary policy": ["rbi.org.in"],
    "sebi": ["sebi.gov.in"],
    "securities regulation": ["sebi.gov.in"],
    "stock exchange": ["nseindia.com", "bseindia.com"],
    "nse": ["nseindia.com"],
    "bse": ["bseindia.com"],
    "company law": ["mca.gov.in", "indiacode.nic.in"],
    "government statistics": ["mospi.gov.in", "data.gov.in"],
    "inflation india": ["mospi.gov.in", "rbi.org.in"],
    "union budget": ["indiabudget.gov.in", "finmin.gov.in"],
    "tax": ["incometax.gov.in", "cbic.gov.in"],
    "tcs": ["tcs.com"],
    "infosys": ["infosys.com"],
    "reliance industries": ["ril.com"],
    "hdfc bank": ["hdfcbank.com"],
    "icici bank": ["icicibank.com"],
    "wipro": ["wipro.com"],
    "hcltech": ["hcltech.com"],
    "bharti airtel": ["airtel.in"],
    "itc": ["itcportal.com"],
}

# Known official registrable domains. Extend as entities are added.
ENTITY_DOMAINS = {
    "tcs": ["tcs.com"], "tata consultancy services": ["tcs.com"],
    "infosys": ["infosys.com"], "reliance industries": ["ril.com"],
    "hdfc bank": ["hdfcbank.com"], "icici bank": ["icicibank.com"],
    "wipro": ["wipro.com"], "hcltech": ["hcltech.com"],
    "airtel": ["airtel.in"], "itc": ["itcportal.com"],
}

SECONDARY_DOMAINS = [
    "reuters.com", "bloomberg.com", "moneycontrol.com",
    "economictimes.indiatimes.com", "livemint.com",
]


def official_domains_for_query(query: str) -> List[str]:
    text = re.sub(r"[^a-z0-9 ]", " ", (query or "").lower())
    selected = []
    for phrase, domains in OFFICIAL_DOMAINS.items():
        if phrase in text:
            selected.extend(domains)
    for entity, domains in ENTITY_DOMAINS.items():
        if re.search(r"\b" + re.escape(entity) + r"\b", text):
            selected.extend(domains)
    # Generic Indian public-sector sources are useful for India-specific questions.
    if any(term in text for term in ("india", "indian", "rbi", "rupee", "repo rate")):
        selected.extend(["rbi.org.in", "sebi.gov.in", "nseindia.com", "mca.gov.in"])
    return list(dict.fromkeys(selected))


def source_is_official(url: str, preferred_domains: List[str] = None) -> bool:
    host = (urlparse(url or "").hostname or "").lower().removeprefix("www.")
    if not host:
        return False
    if host.endswith(".gov.in") or host.endswith(".gov") or host.endswith(".nic.in"):
        return True
    domains = list(preferred_domains or [])
    domains += [d for values in ENTITY_DOMAINS.values() for d in values]
    domains += [d for values in OFFICIAL_DOMAINS.values() for d in values]
    return any(host == d or host.endswith("." + d) for d in set(domains))


def rank_source(result: dict, preferred_domains: List[str] = None) -> int:
    url = result.get("url", "")
    if source_is_official(url, preferred_domains):
        return 100
    host = (urlparse(url).hostname or "").lower()
    if host.endswith(".gov.in") or host.endswith(".gov") or host.endswith(".nic.in"):
        return 90
    if any(host == d or host.endswith("." + d) for d in SECONDARY_DOMAINS):
        return 60
    return 30
