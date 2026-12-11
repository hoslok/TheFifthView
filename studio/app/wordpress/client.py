"""Authenticated WordPress REST API client (Application Passwords over HTTPS)."""

import httpx
from app.config import StudioSettings


class WordPressClient:
    def __init__(self, settings: StudioSettings) -> None:
        self.settings = settings
        self.base_url = settings.wp_site_url.rstrip("/")
        self.timeout = float(settings.wp_request_timeout_seconds)

    def _auth(self) -> tuple[str, str]:
        if not self.settings.wp_api_user or not self.settings.wp_app_password:
            raise RuntimeError("WordPress API credentials are not configured in .env.")
        return (self.settings.wp_api_user, self.settings.wp_app_password)

    def _ensure_https_unless_local(self) -> None:
        if self.base_url.startswith("https://"):
            return
        if self.base_url.startswith(("http://localhost", "http://127.0.0.1", "http://fifth-view.local")):
            return
        raise RuntimeError("Remote WordPress REST API connections must use HTTPS.")

    async def test_connection(self) -> dict:
        self._ensure_https_unless_local()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            r = await client.get(
                f"{self.base_url}/wp-json/fifth-view/v1/health",
                auth=self._auth(),
            )
            r.raise_for_status()
            return r.json()

    async def export_draft(self, package: dict) -> dict:
        self._ensure_https_unless_local()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            r = await client.post(
                f"{self.base_url}/wp-json/fifth-view/v1/articles/import",
                auth=self._auth(),
                json=package,
            )
            r.raise_for_status()
            return r.json()
