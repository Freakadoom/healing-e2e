import re

from openai import OpenAI

from healing_e2e import config
from healing_e2e.schemas import GeneratedTest


class LLMClient:
    def __init__(
        self,
        api_key: str = config.LLM_API_KEY,
        base_url: str | None = config.LLM_BASE_URL,
        model: str = config.MODEL_NAME,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url
        self.model = model

    def generate_test(self, scenario: str, last_error: str | None = None) -> str:
        if not self.api_key:
            return self._fallback_test(scenario, last_error)

        prompt = (
            "Write a pytest test using playwright.sync_api: call sync_playwright() "
            "inside a plain test function, without the pytest-playwright plugin. "
            f"Scenario: {scenario}. "
            "Return only Python code, no markdown fences, no explanations."
        )
        if last_error:
            prompt += (
                f"\nThe previous version failed with this error:\n{last_error}\n"
                "Fix the test."
            )

        client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        response = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
        )
        code = (response.choices[0].message.content or "").strip()
        if code.startswith("```"):
            code = re.sub(r"^```[a-zA-Z]*\n?", "", code)
            code = re.sub(r"\n?```$", "", code)
        return GeneratedTest(code=code).code

    @staticmethod
    def _fallback_test(scenario: str, last_error: str | None) -> str:
        match = re.search(r"https?://[^\s\"']+", scenario)
        url = match.group(0) if match else "about:blank"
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
