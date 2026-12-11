"""Claim-aware and domain-aware source classification for Indian policy research."""

from urllib.parse import urlparse
from app.models import SourceType


PRIMARY_LEGAL_DOMAINS = ("indiacode.nic.in", "legislative.gov.in", "egazette.gov.in")
JUDICIAL_DOMAINS = ("sci.gov.in", "main.sci.gov.in", "indiankanoon.org")
PARLIAMENTARY_DOMAINS = ("sansad.in", "loksabhadocs.nic.in", "rsdebate.nic.in", "prsindia.org")
PRIMARY_STAT_DOMAINS = ("mospi.gov.in", "rbi.org.in", "censusindia.gov.in", "eci.gov.in", "cag.gov.in")
GOVT_DOMAINS = (".gov.in", ".nic.in", "pib.gov.in")
THINK_TANK_DOMAINS = ("orfonline.org", "cprindia.org", "icrier.org", "nipfp.org.in", "vidhilegalpolicy.in", "carnegieendowment.org")


def classify_source(url: str, title: str = "", publisher: str = "") -> SourceType:
    host = (urlparse(url).hostname or "").lower()
    if any(d in host for d in PRIMARY_LEGAL_DOMAINS):
        return "primary_legal"
    if any(d in host for d in JUDICIAL_DOMAINS):
        return "judicial"
    if any(d in host for d in PARLIAMENTARY_DOMAINS):
        return "parliamentary"
    if any(d in host for d in PRIMARY_STAT_DOMAINS):
        return "primary_stat"
    if any(host.endswith(d) or d in host for d in GOVT_DOMAINS):
        return "govt_statement"
    if any(d in host for d in THINK_TANK_DOMAINS):
        return "think_tank"
    if "arxiv.org" in host or "doi.org" in host or ".edu" in host or ".ac.in" in host:
        return "academic"
    return "secondary_reporting"
