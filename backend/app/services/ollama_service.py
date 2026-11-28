import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


DEFAULT_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "phi4-mini:latest"


class OllamaError(Exception):
    pass


class OllamaService:
    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: int = 180,
    ):
        self.base_url = (
            base_url
            or os.getenv("OLLAMA_BASE_URL")
            or DEFAULT_BASE_URL
        ).rstrip("/")

        self.model = (
            model
            or os.getenv("AFRITECHMIND_DEFAULT_MODEL")
            or DEFAULT_MODEL
        )

        self.timeout = timeout

    def _request(self, endpoint: str, payload: dict | None = None) -> dict:
        url = f"{self.base_url}{endpoint}"

        headers = {
            "Content-Type": "application/json",
        }

        auth_token = os.getenv("OLLAMA_AUTH_TOKEN")
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        data = None

        if payload is not None:
            data = json.dumps(payload).encode("utf-8")

        request = Request(
            url,
            data=data,
            headers=headers,
            method="POST" if data else "GET",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))

        except HTTPError as error:
            details = error.read().decode("utf-8", errors="replace")
            raise OllamaError(
                f"Ollama returned HTTP {error.code}: {details}"
            ) from error

        except URLError as error:
            raise OllamaError(
                f"Cannot connect to Ollama at {self.base_url}: {error.reason}"
            ) from error

        except TimeoutError as error:
            raise OllamaError("Ollama request timed out.") from error

        except json.JSONDecodeError as error:
            raise OllamaError("Ollama returned an invalid response.") from error

    def is_available(self) -> bool:
        try:
            self._request("/api/tags")
            return True
        except OllamaError:
            return False

    def list_models(self) -> list[dict]:
        result = self._request("/api/tags")
        return result.get("models", [])

    def generate(
        self,
        prompt: str,
        model: str | None = None,
        system: str | None = None,
    ) -> str:
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        messages = []

        if system:
            messages.append({
                "role": "system",
                "content": system,
            })

        messages.append({
            "role": "user",
            "content": prompt,
        })

        result = self._request(
            "/api/chat",
            {
                "model": model or self.model,
                "messages": messages,
                "stream": False,
            },
        )

        message = result.get("message", {})
        content = message.get("content", "")

        if not content:
            raise OllamaError("The model returned an empty response.")

        return content


if __name__ == "__main__":
    service = OllamaService()

    print("AFRITECHMIND LOCAL AI TEST")
    print("=" * 40)

    if not service.is_available():
        print("Ollama is unavailable.")
        raise SystemExit(1)

    print("Ollama connection: READY")
    print(f"Default model: {service.model}")

    print("\nAvailable models:")

    for item in service.list_models():
        print(f"- {item.get('name', 'Unknown')}")

    print("\nSending test question to local AI...")

    try:
        answer = service.generate(
            "Explain what AfriTechMind is in one short sentence."
        )

        print("\nAI RESPONSE:")
        print(answer)

        print("\nLOCAL AI TEST: SUCCESS")

    except (OllamaError, ValueError) as error:
        print(f"\nLOCAL AI TEST FAILED: {error}")
        raise SystemExit(1)

