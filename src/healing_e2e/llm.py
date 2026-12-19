import re

from openai import OpenAI

from healing_e2e import config
from healing_e2e.schemas import GeneratedTest


def _fallback_test(scenario: str) -> str:
    match = re.search(r"https?://[^\s\"']+", scenario)
    url = match.group(0) if match else "https://example.com"
    return f'''from playwright.sync_api import sync_playwright


def test_example():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto("{url}")
        assert "Example Domain" in page.title()
        browser.close()
'''


def generate_test(scenario: str, last_error: str | None = None) -> str:
    if not config.LLM_API_KEY:
        return _fallback_test(scenario)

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

    client = OpenAI(api_key=config.LLM_API_KEY, base_url=config.LLM_BASE_URL)
    response = client.chat.completions.create(
        model=config.MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
    )
    code = (response.choices[0].message.content or "").strip()
    if code.startswith("```"):
        code = re.sub(r"^```[a-zA-Z]*\n?", "", code)
        code = re.sub(r"\n?```$", "", code)
    return GeneratedTest(code=code).code
