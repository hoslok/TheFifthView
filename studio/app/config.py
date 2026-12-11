"""Application settings loaded from .env without ever exposing secrets."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]


class StudioSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    studio_host: str = "127.0.0.1"
    studio_port: int = 8420
    studio_db_path: str = str(ROOT_DIR / "studio" / "data" / "fifth_view.sqlite")

    # Research provider configuration
    research_provider: str = "hybrid"  # exa | openrouter | hybrid
    exa_api_key: str = ""
    exa_base_url: str = "https://api.exa.ai"
    exa_search_type: str = "auto"

    # OpenRouter configuration
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_default_model: str = "amazon/ergo-1.0"
    openrouter_verifier_model: str = "amazon/ergo-1.0"
    openrouter_search_engine: str = "auto"

    # Per-stage configurable OpenRouter models (fallback to openrouter_default_model)
    model_research_plan: str = ""
    model_research_synthesis: str = ""
    model_perspective_write: str = ""
    model_claim_extract: str = ""
    model_verifier: str = ""
    model_comparison_seo: str = ""

    default_max_topic_budget_usd: float = 2.50
    monthly_budget_limit_usd: float = 50.00
    max_research_rounds: int = 2
    max_search_queries_per_topic: int = 12
    max_tool_call_iterations: int = 8

    wp_site_url: str = "https://example.in"
    wp_api_user: str = "fv_importer"
    wp_app_password: str = ""
    wp_request_timeout_seconds: int = 30

    def model_for_stage(self, stage: str) -> str:
        mapping = {
            "research_plan": self.model_research_plan,
            "research_dossier": self.model_research_synthesis,
            "shared_background": self.model_perspective_write,
            "perspective_write": self.model_perspective_write,
            "claim_extract": self.model_claim_extract,
            "semantic_verify": self.model_verifier or self.openrouter_verifier_model,
            "cross_perspective": self.model_verifier or self.openrouter_verifier_model,
            "comparison_and_seo": self.model_comparison_seo,
        }
        return mapping.get(stage) or self.openrouter_default_model

    @property
    def schema_path(self) -> Path:
        return ROOT_DIR / "shared" / "schemas" / "article_package.v1.schema.json"

    @property
    def prompts_dir(self) -> Path:
        return ROOT_DIR / "studio" / "prompts" / "v1"


def get_settings() -> StudioSettings:
    return StudioSettings()
