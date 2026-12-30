# FinCouncil

A multi-agent investment committee that reviews spending proposals and produces a structured decision memo. A supervisor agent (the Chair) coordinates three specialists, then combines their reports into a recommendation that is checked against deterministic corporate rules.

Built with [LangGraph](https://langchain-ai.github.io/langgraph/), `langgraph-supervisor`, and Groq-hosted LLMs, with optional [LangSmith](https://smith.langchain.com/) tracing.

## How it works

```
                    ┌──────────────────┐
   Proposal ──────▶ │  council_chair   │ ──────▶ Decision memo
                    │   (supervisor)   │
                    └───┬──────┬────┬──┘
                        │      │    │
          ┌─────────────┘      │    └──────────────┐
          ▼                    ▼                   ▼
 compliance_auditor      quant_analyst      market_researcher
   (policy lookup)     (NPV, ROI, payback)      (web search)
```

1. The **compliance auditor** checks the proposal against the policy rules in `data/policies.json`.
2. The **quant analyst** calculates financial metrics: total cost, total benefit, ROI, payback months and NPV.
3. The **market researcher** gathers external vendor and market context.
4. The **Chair** writes a committee summary once all three have reported.
5. The summary is converted into a typed `DecisionMemo`. The delegation-of-authority (DoA) tier and the human sign-off requirement are then set by deterministic code, not by the LLM.

If the structured memo can't be produced, the decision defaults to `ESCALATE`, so a failure can never approve spending.

## Decision memo

| Field | Description |
|---|---|
| `decision` | `APPROVE`, `APPROVE_WITH_CONDITIONS`, `REJECT` or `ESCALATE` |
| `risk_level` | `LOW`, `MEDIUM` or `HIGH` |
| `doa_tier` | Approval tier derived from the proposal amount |
| `needs_human_review` | Whether human sign-off is required |
| `signoff_reason` | Why sign-off is (or is not) required |
| `executive_summary` | Short summary of the committee's view |
| `compliance_findings`, `financial_findings`, `market_findings` | Findings from each specialist |
| `recommended_actions` | Required next steps |

## Business rules

Defined in `core/rules.py`:

| Rule | Value |
|---|---|
| Tier 1 (department manager) | up to $25,000 |
| Tier 2 (chief financial officer) | up to $100,000 |
| Tier 3 (chief executive officer, investment committee) | above $100,000 |
| Default discount rate | 10% |
| Maximum payback period | 24 months |
| Minimum ROI | 20% |

Human sign-off is required when the amount exceeds the CFO threshold, the risk level is `HIGH`, or the decision is `REJECT` or `ESCALATE`.

## Tech stack

| Tool | Role in the project |
|---|---|
| [LangGraph](https://langchain-ai.github.io/langgraph/) and `langgraph-supervisor` | Runs the Chair and the three specialist agents as a supervised graph |
| [LangChain](https://python.langchain.com/) | Agent creation (`create_agent`) and tool definitions |
| [Groq](https://groq.com/) with `gpt-oss-120b` | LLM inference for all agents |
| [Pydantic](https://docs.pydantic.dev/) and `pydantic-settings` | Typed inputs, structured decision memo and configuration |
| [LangSmith](https://smith.langchain.com/) | Tracing and debugging of every council run |
| DuckDuckGo search (`ddgs`) | Web search for the market researcher |
| Docker | Packaging, so the app runs the same on any machine |
| Python 3.11+ | Language and runtime |

## Project structure

```
.
├── main.py              # CLI entry point
├── agents/
│   ├── supervisor.py    # Chair, council graph, memo synthesis, run_council()
│   ├── workers.py       # The three specialist agents
│   └── tools.py         # Policy lookup, financial calculation, web search
├── core/
│   ├── models.py        # Pydantic models (ProposalInput, DecisionMemo, ...)
│   └── rules.py         # DoA tiers, financial metrics, sign-off rules
├── infra/
│   ├── config.py        # Settings loaded from environment / .env
│   └── llm.py           # Groq LLM and LangSmith setup
├── data/
│   ├── policies.json    # Policy rules used by the compliance auditor
│   └── sample_cases.json
├── requirements.txt
└── Dockerfile
```

## Getting started

### Prerequisites

- Python 3.11 or newer
- A [Groq](https://console.groq.com/) API key
- Optional: a LangSmith API key for tracing

### Installation

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

### Configuration

Create a `.env` file (never commit it):

```
GROQ_API_KEY=your_groq_key
GROQ_MODEL=openai/gpt-oss-120b
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your_langsmith_key
LANGSMITH_PROJECT=fincouncil-milestone2
```

| Variable | Default | Description |
|---|---|---|
| `GROQ_API_KEY` | none | Groq API key |
| `GROQ_MODEL` | see `infra/config.py` | Model used by all agents |
| `GROQ_TEMPERATURE` | `0.0` | Sampling temperature |
| `GROQ_MAX_RETRIES` | `3` | LLM request retries |
| `LANGSMITH_TRACING` | `true` | Enable LangSmith tracing |
| `LANGSMITH_API_KEY` | none | LangSmith API key |
| `LANGSMITH_PROJECT` | `fincouncil-milestone2` | LangSmith project name |
| `MAX_AGENT_STEPS` | `12` | Step limit for agent runs |

### Run

```bash
python main.py              # first sample case
python main.py --case 1     # another sample case
```

The output has two parts: the agent trace (who said or called what) and the final decision memo as JSON.

## Proposal format

Sample cases live in `data/sample_cases.json`:

```json
{
  "title": "Customer Support Chatbot",
  "department": "Customer Service",
  "vendor": "Acme AI",
  "amount": 45000,
  "expected_annual_benefit": 30000,
  "description": "Chatbot to handle common customer questions.",
  "project_years": 3
}
```

## Docker

```bash
docker build -t fincouncil:v1 .
docker run --rm --env-file .env fincouncil:v1 --case 0
```


## Troubleshooting

- **`tool_use_failed` / unknown tool such as `open_file` from Groq:** `gpt-oss` models sometimes call built-in tools that aren't offered. Retrying usually works, and the agent prompts tell the model to use only its own tools. Switching to a Llama 70B model also helps.
- **`FileNotFoundError` for `sample_cases.json`:** check that `data/` is inside the project root that `infra/config.py` resolves.
- **Empty API keys when running locally:** check that `.env` is in a folder that `config.py` searches.

## Limitations

- Financial metrics assume level annual benefits and a fixed discount rate.
- The market researcher's output depends on the web search tool and is not verified.
- This is a decision-support demo. It is not financial or legal advice, and a person should review the memo before any spending is approved.

## License

Add your license here.
