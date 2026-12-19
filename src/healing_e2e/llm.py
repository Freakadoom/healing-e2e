import re

from openai import OpenAI

from healing_e2e import config
from healing_e2e.schemas import GeneratedTest


class LLMClient:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        self.api_key = config.LLM_API_KEY if api_key is None else api_key
        self.base_url = config.LLM_BASE_URL if base_url is None else base_url
        self.model = config.MODEL_NAME if model is None else model
        self.timeout = timeout

    def generate_test(self, scenario: str, url: str, last_error: str | None = None) -> str:
        prompt = (
            "Write a pytest test using playwright.sync_api: call sync_playwright() "
            "inside a plain test function, without the pytest-playwright plugin. "
            f"Scenario: {scenario}. Target URL: {url}. "
            "Return only Python code, no markdown fences, no explanations."
        )
        if last_error:
            prompt += (
                f"\nThe previous version failed with this error:\n{last_error}\n"
                "Fix the test."
            )

        client = OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=self.timeout)
        response = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
        )
        code = (response.choices[0].message.content or "").strip()
        if code.startswith("```"):
            code = re.sub(r"^```[a-zA-Z]*\n?", "", code)
            code = re.sub(r"\n?```$", "", code)
        return GeneratedTest(code=code).code


class FallbackGenerator:
    """Deterministic offline generator for demos without an API key."""

    def generate_test(self, scenario: str, url: str, last_error: str | None = None) -> str:
        expected_title = "Example Domain" if last_error else "WRONG TITLE"
        return f'''from playwright.sync_api import sync_playwright


def test_example():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto("{url}")
        assert "{expected_title}" in page.title()
        browser.close()
'''
