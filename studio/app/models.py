"""Pydantic v2 domain, research, verification, and article-package models."""

from typing import Literal, Optional
from pydantic import BaseModel, Field

PerspectiveKey = Literal["far_left", "centre_left", "centre", "centre_right", "far_right"]

SourceType = Literal[
    "primary_legal",
    "primary_stat",
    "govt_statement",
    "judicial",
    "parliamentary",
    "academic",
    "independent_report",
    "think_tank",
    "original_reporting",
    "secondary_reporting",
    "editorial_commentary",
    "party_statement",
    "advocacy_statement",
    "unverified",
]

RetrievalStatus = Literal[
    "full_document",
    "partial_document",
    "snippet_only",
    "access_denied",
    "paywalled",
    "extraction_failed",
    "source_unavailable",
]

ClaimType = Literal[
    "historical_fact",
    "current_factual_assertion",
    "legal_fact",
    "legal_interpretation",
    "numerical_assertion",
    "direct_quotation",
    "attributed_statement",
    "causal_claim",
    "empirical_generalisation",
    "prediction",
    "conditional_scenario",
    "normative_judgment",
    "ideological_argument",
    "policy_recommendation",
]

VerificationVerdict = Literal[
    "supported",
    "partially_supported",
    "contradicted",
    "insufficient_evidence",
    "outdated",
    "misleading_context",
    "incorrect_attribution",
    "unverifiable",
    "opinion",
    "conditional",
]

SeverityLevel = Literal["critical", "high", "medium", "low", "informational"]


class SearchResultItem(BaseModel):
    url: str
    title: str
    snippet: str = ""
    publisher: str = ""
    publication_date: str = ""
    query: str = ""
    provider: str = "openrouter:web_search"


class SourceRecord(BaseModel):
    source_id: str
    original_url: str
    canonical_url: str = ""
    title: str
    publisher: str = ""
    author: str = ""
    publication_date: str = ""
    source_type: SourceType = "secondary_reporting"
    retrieval_status: RetrievalStatus = "snippet_only"
    retrieval_timestamp: str
    content_hash: str = ""
    extraction_method: str = ""
    syndication_group_id: str = ""
    limitations: str = ""


class EvidencePassage(BaseModel):
    evidence_id: str
    source_id: str
    passage_text: str
    section_heading: str = ""
    page_number: Optional[int] = None
    document_location: str = ""
    extraction_confidence: float = 1.0
    passage_hash: str


class ExtractedClaim(BaseModel):
    claim_id: str
    perspective_id: str
    original_sentence: str
    claim_text: str
    claim_type: ClaimType
    materiality: Literal["critical", "high", "medium", "low"] = "medium"
    cited_source_ids: list[str] = Field(default_factory=list)
    relevant_date: Optional[str] = None
    numerical_value: Optional[float] = None
    numerical_unit: Optional[str] = None


class VerificationResult(BaseModel):
    claim_id: str
    verdict: VerificationVerdict
    relevant_evidence_ids: list[str] = Field(default_factory=list)
    explanation: str
    contradictory_evidence: str = ""
    missing_context: str = ""
    required_qualification: str = ""
    recommended_action: str = ""


class VerificationFinding(BaseModel):
    finding_id: str
    claim_id: Optional[str] = None
    perspective_id: str
    check_source: str
    severity: SeverityLevel
    status: Literal["open", "resolved_corrected", "resolved_qualified", "overridden_by_human"] = "open"
    explanation: str
    recommended_action: str = ""


class BackgroundSection(BaseModel):
    heading: str
    body_html: str
    citation_ids: list[str] = Field(default_factory=list)


class SharedBackground(BaseModel):
    sections: list[BackgroundSection]
    uncertainties: list[str] = Field(default_factory=list)


class PerspectiveContent(BaseModel):
    id: PerspectiveKey
    label: str
    headline: str
    subtitle: str
    thesis: str
    body_html: str
    citation_ids: list[str] = Field(default_factory=list)
    reading_time_minutes: int = 4
    editorial_notes: str = ""


class ComparisonRow(BaseModel):
    dimension: str
    far_left: str
    centre_left: str
    centre: str
    centre_right: str
    far_right: str


class ComparisonData(BaseModel):
    agreements: list[str] = Field(default_factory=list)
    disagreements: list[str] = Field(default_factory=list)
    rows: list[ComparisonRow] = Field(default_factory=list)
    unresolved_questions: list[str] = Field(default_factory=list)


class SEOMetadata(BaseModel):
    seo_title: str
    meta_description: str
    og_title: str = ""
    og_description: str = ""
    image_alt_suggestion: str = ""


class VerificationSummary(BaseModel):
    critical_unresolved: int = 0
    high_unresolved: int = 0
    medium_unresolved: int = 0
    supported_claims: int = 0
    gate_passed: bool = False
    cutoff_date: str
    notes: str = ""


class ArticlePackageV1(BaseModel):
    schema_version: Literal["1.0.0"] = "1.0.0"
    external_id: str
    is_dev_fixture: bool = False
    title: str
    slug: str
    editorial_summary: str
    category: str
    tags: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    is_evergreen: bool = False
    ads_disabled: bool = False
    research_cutoff_date: str
    shared_background: SharedBackground
    perspectives: dict[PerspectiveKey, PerspectiveContent]
    comparison: ComparisonData
    sources: list[dict]
    corrections: list[dict] = Field(default_factory=list)
    seo: SEOMetadata
    verification_summary: VerificationSummary
