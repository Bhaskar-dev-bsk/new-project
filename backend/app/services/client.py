import httpx
from app.config import get_settings

settings = get_settings()


class ServiceClient:
    def __init__(self, base_url: str, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def get(self, path: str) -> dict:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(f"{self.base_url}{path}")
            resp.raise_for_status()
            return resp.json()

    async def post(
        self,
        path: str,
        json: dict | None = None,
        files: dict | None = None,
        params: dict | None = None,
    ) -> dict:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{self.base_url}{path}", json=json, files=files, params=params
            )
            resp.raise_for_status()
            return resp.json()

    async def post_bytes(self, path: str, json: dict) -> bytes:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(f"{self.base_url}{path}", json=json)
            resp.raise_for_status()
            return resp.content

    async def health(self) -> str:
        try:
            await self.get("/health")
            return "up"
        except Exception:
            return "down"


vision_client = ServiceClient(settings.vision_service_url)
recognition_client = ServiceClient(settings.recognition_service_url)
llm_client = ServiceClient(settings.llm_service_url, timeout=30.0)
tts_client = ServiceClient(settings.tts_service_url, timeout=60.0)
translation_client = ServiceClient(settings.translation_service_url, timeout=30.0)
