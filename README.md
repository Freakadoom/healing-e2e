# healing-e2e

[Русский](#русский) | [English](#english)

---

## Русский

**CLI self-healing агент**: генерирует Playwright-тест по сценарию на естественном языке, запускает его и, если тест падает, скормливает ошибку обратно в LLM и чинит тест — до `max_attempts` попыток.

### Архитектура

Service Objects + Dependency Injection — как `app/services` в Rails. Бизнес-логика в классах, зависимости передаются через `__init__`, CLI тонкий.

| Модуль | Ответственность | Аналогия в Rails |
|---|---|---|
| `cli.py` | разбор аргументов, сборка зависимостей, вывод | контроллер / rake task |
| `healer.py` (`Healer`) | оркестрация цикла: генерация → запуск → починка | Service Object (`TestHealingService.call`) |
| `llm.py` (`LLMClient`) | генерация кода теста (LLM или fallback) | клиент внешнего API в `app/services` |
| `runner.py` (`TestRunner`) | запуск pytest, сохранение логов | обёртка над `system("bundle exec rspec")` |
| `server.py` (`LocalSite`) | локальный HTTP-сервер фикстуры на свободном порту | тестовый сервер Capybara |
| `schemas.py` | Pydantic-контракты данных | dry-schema |
| `config.py` | настройки из `.env` | credentials |

### Стек

Python 3.12 · uv (пакеты и окружение, аналог bundler) · Playwright · Pydantic v2 · Typer · pytest · ruff · mypy

### Быстрый старт

```bash
uv sync
uv run playwright install chromium
uv run healing-e2e run local "check title" --max-attempts 3
```

`local` — полностью локальное демо без сети и без API-ключа: фикстура `tests/fixtures/site/index.html` отдаётся через `ThreadingHTTPServer` на `127.0.0.1` со свободным портом.

### Как это работает

1. **Попытка 1** — генерируется тест с заведомо неверным ожиданием (`WRONG TITLE`), он падает на assert за ~0.8 с (`runs/<timestamp>/attempt_1.log`).
2. Хвост вывода pytest (последние 4000 символов) передаётся в генератор как `last_error`.
3. **Попытка 2** — генерируется исправленный тест (`Example Domain`), он проходит (`attempt_2.log`).
4. Все артефакты (код и лог каждой попытки) лежат в `runs/<timestamp>/`.

Весь цикл занимает ~3 секунды и детерминирован: успех ровно на 2-й попытке.

### Два режима

- **Fallback-симуляция** (без `LLM_API_KEY`): детерминированный сценарий «сломанный тест → починка» для демо и тестов. Работает без сети.
- **Реальный LLM**: задайте в `.env` (шаблон — `.env.example`) `LLM_API_KEY`, `LLM_BASE_URL`, `MODEL_NAME`. Подойдёт любой OpenAI-совместимый эндпоинт. Тогда тест генерирует модель, а цикл починки чинит реальные ошибки.

```bash
uv run healing-e2e run https://your-site.com "click submit and check success message" --max-attempts 3
```

### Что это демонстрирует для AI Engineer

- **Агентный tool-loop**: observe (вывод pytest) → reason (LLM с `last_error`) → act (новый тест) — базовый паттерн LLM-агентов с инструментами.
- **Обработка ошибок**: ошибка исполнения — не стоп, а сигнал для следующей итерации; бюджет попыток ограничен.
- **DI и тестируемость**: сервисы изолированы, в тестах подставляются локальные пути и fallback-клиент.
- **Детерминированные тесты агентной логики**: весь цикл проверяется unit-тестами без сети и без платных вызовов API.
- **Контроль стоимости**: fallback-режим и лимит попыток; в реальный LLM уходит только хвост ошибки, а не весь лог.

### Достижения (STAR)

- **S**: E2E-тесты на Playwright ломались при изменениях верстки и требовали ручной починки. **T**: сократить время починки. **A**: спроектировал self-healing агента (генерация → запуск → анализ ошибки → регенерация) на Python 3.12 с Service Objects + DI. **R**: типовой сбой заголовка чинится автоматически за 2 попытки и ~3 секунды без участия человека.
- **S**: демо агентного цикла зависело от внешней сети и было флаки (сетевой таймаут съедал попытку). **T**: сделать демо детерминированным. **A**: поднял локальную фикстуру через `ThreadingHTTPServer` на свободном порту, заменил внешний URL на `127.0.0.1`. **R**: 100% воспроизводимость — успех ровно на 2-й попытке, прогон ~3 с, unit-тесты зелёные без сети.
- **S**: агентную логику сложно тестировать из-за платных и недетерминированных вызовов LLM. **T**: покрыть цикл тестами. **A**: внедрил fallback-режим `LLMClient` и DI (`tmp_path`, локальный сервер), написал unit-тесты полного цикла и артефактов. **R**: CI проверяет весь цикл починки без API-ключа и без сети; ruff + mypy + pytest зелёные.
- **S**: Python-проект без гарантий качества кода. **T**: настроить инженерную дисциплину. **A**: uv-окружение с lock-файлом, ruff (E/F/I/N/UP/B/SIM/PL), mypy, GitHub Actions CI на каждый push/PR. **R**: единый воспроизводимый пайплайн проверки для контрибьюторов.

---

## English

**CLI self-healing agent**: generates a Playwright test from a natural-language scenario, runs it, and if it fails, feeds the error back into the LLM and heals the test — up to `max_attempts` attempts.

### Architecture

Service Objects + Dependency Injection — like `app/services` in Rails. Business logic lives in classes, dependencies are injected via `__init__`, the CLI stays thin.

| Module | Responsibility | Rails analogy |
|---|---|---|
| `cli.py` | argument parsing, dependency wiring, output | controller / rake task |
| `healer.py` (`Healer`) | orchestrates the loop: generate → run → heal | Service Object (`TestHealingService.call`) |
| `llm.py` (`LLMClient`) | test code generation (LLM or fallback) | external API client in `app/services` |
| `runner.py` (`TestRunner`) | runs pytest, saves logs | wrapper around `system("bundle exec rspec")` |
| `server.py` (`LocalSite`) | local fixture HTTP server on a free port | Capybara test server |
| `schemas.py` | Pydantic data contracts | dry-schema |
| `config.py` | settings from `.env` | credentials |

### Stack

Python 3.12 · uv (packages & env, the bundler analogue) · Playwright · Pydantic v2 · Typer · pytest · ruff · mypy

### Quick start

```bash
uv sync
uv run playwright install chromium
uv run healing-e2e run local "check title" --max-attempts 3
```

`local` is a fully local demo — no network, no API key: the fixture `tests/fixtures/site/index.html` is served by `ThreadingHTTPServer` on `127.0.0.1` with an OS-assigned free port.

### How it works

1. **Attempt 1** — a test with a deliberately wrong expectation (`WRONG TITLE`) is generated; it fails on the assert in ~0.8s (`runs/<timestamp>/attempt_1.log`).
2. The tail of the pytest output (last 4000 chars) is passed back to the generator as `last_error`.
3. **Attempt 2** — the fixed test (`Example Domain`) is generated and passes (`attempt_2.log`).
4. All artifacts (code and log of every attempt) are stored in `runs/<timestamp>/`.

The whole loop takes ~3 seconds and is deterministic: success on exactly the 2nd attempt.

### Two modes

- **Fallback simulation** (no `LLM_API_KEY`): a deterministic "broken test → heal" scenario for demos and tests. Works offline.
- **Real LLM**: set `LLM_API_KEY`, `LLM_BASE_URL`, `MODEL_NAME` in `.env` (template: `.env.example`). Any OpenAI-compatible endpoint works. The model generates the test and the healing loop fixes real failures.

```bash
uv run healing-e2e run https://your-site.com "click submit and check success message" --max-attempts 3
```

### What this demonstrates for an AI Engineer role

- **Agentic tool-loop**: observe (pytest output) → reason (LLM with `last_error`) → act (new test) — the core pattern of tool-using LLM agents.
- **Error handling**: an execution failure is a signal for the next iteration, not a stop; the attempt budget is bounded.
- **DI & testability**: services are isolated; tests inject local paths and a fallback client.
- **Deterministic tests of agent logic**: the full loop is covered by unit tests with no network and no paid API calls.
- **Cost control**: fallback mode and an attempt cap; only the error tail goes to the real LLM, not the whole log.

### Achievements (STAR)

- **S**: Playwright E2E tests broke on UI changes and needed manual fixes. **T**: cut repair time. **A**: designed a self-healing agent (generate → run → analyze error → regenerate) in Python 3.12 with Service Objects + DI. **R**: a typical title failure is healed automatically in 2 attempts and ~3 seconds, no human involved.
- **S**: the agent demo depended on external network and was flaky (a network timeout consumed an attempt). **T**: make the demo deterministic. **A**: served a local fixture via `ThreadingHTTPServer` on a free port, replaced the external URL with `127.0.0.1`. **R**: 100% reproducibility — success on exactly attempt 2, ~3s per run, green unit tests offline.
- **S**: agent logic is hard to test due to paid, non-deterministic LLM calls. **T**: cover the loop with tests. **A**: added an `LLMClient` fallback mode and DI (`tmp_path`, local server), wrote unit tests for the full cycle and its artifacts. **R**: CI verifies the entire healing loop without an API key or network; ruff + mypy + pytest green.
- **S**: a Python project with no code-quality guarantees. **T**: set up engineering discipline. **A**: uv environment with a lockfile, ruff (E/F/I/N/UP/B/SIM/PL), mypy, GitHub Actions CI on every push/PR. **R**: one reproducible verification pipeline for contributors.
