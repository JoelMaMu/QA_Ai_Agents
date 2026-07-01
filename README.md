# QA Agents for OWASP WebGoat

A multi-agent AI system that automates the security QA lifecycle against
[OWASP WebGoat](https://owasp.org/www-project-webgoat/), a deliberately
vulnerable training application. The pipeline generates structured
requirements, CVSS risk scores, and executable Playwright test skeletons
without any human input — but never promotes generated tests into the
executable suite without explicit human approval.

This is an **AI Engineering** project. The core value is not the tests
themselves but the design of agents that reason, generate, and orchestrate
end-to-end, from a module definition in a YAML file to a ready-to-review
Playwright stub.

For every design choice in this codebase, see [DECISIONS.md](DECISIONS.md),
a decision log written throughout the build process that traces the reasoning
behind each architectural and implementation choice. It is kept in French,
intentionally — the project is also a learning exercise, and reasoning about
design decisions is easier in one's native language.

## How it works

```
config/webgoat_modules.yaml
         │
         ▼
 Requirements Agent  →  artifacts/requirements/<module>.feature
         │
         ▼
    Risk Agent       →  artifacts/risk_reports/<module>.json
         │
         ▼
 Test Cases Agent    →  artifacts/generated_tests/test_<module>.py
         │
         ▼
  Human review gate  (--approve flag)
         │
         ▼
    tests/webgoat/   ← only writable by explicit human approval
```

Each agent is independently runnable from its own CLI script. The
LangGraph orchestrator chains them when running the full pipeline.
Nothing is ever written to `tests/webgoat/` without the `--approve` flag,
even if the pipeline runs successfully end to end.

## Architecture

The project is built around three design principles that emerged from
experience with LLM-based automation:

**Separate what the LLM should reason about from what the code should
compute.** The Risk Agent asks Claude to estimate eight qualitative CVSS
metrics (attack vector, complexity, impact on confidentiality, etc.). The
numeric score is always derived from those metrics by a deterministic
Python implementation of the official CVSS v3.1 formula, never by the
model. A model arithmetic mistake cannot silently produce a wrong score.

**Test every component in isolation before wiring it up.** Each agent
has a standalone CLI entry point (`run_requirements.py`, `run_risk.py`,
`run_testcases.py`) that lets you validate its output before connecting
it to the next stage. The Test Cases Agent, which needs no API key, was
fully exercised with real output from the Requirements Agent before the
orchestrator was written.

**Defend the deterministic layer against the LLM's natural output
variation.** The first real Claude call revealed that the model produced
a `Background:` block in the Gherkin output — standard syntax, but not
anticipated in the initial parser. The fix was to make the parser robust
to idiomatic Gherkin rather than attempting to restrict the model's
output further with prompt rules. The prompt now documents exactly which
constructs the downstream parser supports, and the parser handles the
full realistic output range.

## Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| Agent orchestration | LangGraph |
| LLM | Anthropic Claude (claude-sonnet-4-6) |
| E2E test framework | Playwright + pytest |
| Requirements format | Gherkin (.feature files) |
| Risk scoring standard | CVSS v3.1 |
| Artifact storage | Flat files under /artifacts (no database) |

## Project structure

```
qa-agents-webgoat/
├── agents/
│   ├── base_agent.py          # Anthropic client, retry logic, shared logging
│   ├── logging_utils.py       # Logger config extracted for agents without LLM
│   ├── modules_config.py      # Shared YAML loader used by all agents
│   ├── gherkin_parser.py      # Deterministic .feature parser
│   ├── requirements_agent.py  # Generates Gherkin .feature files via Claude
│   ├── risk_agent.py          # CVSS v3.1 vector via Claude, score via Python
│   ├── testcase_agent.py      # .feature to Playwright stubs, no LLM call
│   └── orchestrator.py        # LangGraph sequential pipeline with approval gate
├── artifacts/
│   ├── requirements/          # Generated .feature files (one per module)
│   ├── risk_reports/          # Generated JSON risk reports (one per module)
│   └── generated_tests/       # Generated Playwright stubs (one per module)
├── tests/
│   └── webgoat/               # Promoted, human-reviewed, executable tests
├── config/
│   └── webgoat_modules.yaml   # Module definitions: id, OWASP category, risk level
├── prompts/
│   ├── requirements_agent_system.txt
│   └── risk_agent_system.txt
├── run_requirements.py
├── run_risk.py
├── run_testcases.py
├── run_pipeline.py
├── requirements.txt
└── pytest.ini
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your Anthropic API key to .env
```

## Usage

**Run the full pipeline on one or more modules:**

```bash
python run_pipeline.py sqli xss jwt
```

This writes all artifacts to `/artifacts` only. Review the generated
`.feature` files and risk reports, validate the selector placeholders in
the test stubs, then re-run with approval to promote to the executable suite:

```bash
python run_pipeline.py sqli xss jwt --approve
```

**Run a single agent in isolation:**

```bash
python run_requirements.py sqli          # Generate Gherkin requirements
python run_risk.py sqli                  # Score CVSS risk
python run_testcases.py sqli             # Generate Playwright stubs
```

**Available module ids:** `sqli`, `xss`, `auth`, `idor`, `jwt`, `csrf`

## Modules covered

| Module | OWASP Category | Risk Level |
|---|---|---|
| sqli | A03:2021 - Injection | Critical |
| xss | A03:2021 - Injection | High |
| auth | A07:2021 - Identification and Authentication Failures | High |
| idor | A01:2021 - Broken Access Control | High |
| jwt | A02:2021 - Cryptographic Failures | Critical |
| csrf | A01:2021 - Broken Access Control | Medium |

## What is generated per module

**Gherkin requirements** (`artifacts/requirements/<module>.feature`): a
feature file with at minimum three tagged scenarios — `@nominal` for the
expected legitimate flow, `@edge-case` for boundary and malformed inputs,
and `@attack` for a realistic exploitation attempt specific to that
vulnerability class.

**Risk report** (`artifacts/risk_reports/<module>.json`): a structured
report with the CVSS v3.1 base vector estimated by Claude, the numeric
score computed deterministically in Python, a severity label, and a
justification paragraph.

**Playwright stubs** (`artifacts/generated_tests/test_<module>.py`): one
pytest function per scenario, with each Gherkin step as a comment followed
by an explicit `TODO` selector placeholder. Every stub calls
`pytest.skip(...)` so it cannot accidentally pass before real selectors
are added.

## Design constraints

No agent writes to `tests/webgoat/` without the `--approve` flag. No API
key is ever hardcoded — only read from `.env` via `python-dotenv`. All
system prompts are versioned as plain text files under `/prompts`, never
embedded as strings in business logic. Logs and intermediate artifacts are
never deleted automatically.

## Target application

OWASP WebGoat running locally at `http://localhost:8080/WebGoat`.
WebGoat is a deliberately vulnerable application designed for authorized
security training. No real systems are targeted.
