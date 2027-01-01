# Multi-Agent Customer Support System

A support assistant for a fictional online store, ShopNest. AI agents answer questions from the store's own documents. A **person takes over at once** when the customer asks for one, is very angry, raises a serious topic, or when the AI cannot give a checked answer.

All customers, orders and policies in this project are made up.

New here? Read the [project guide in 10 phases](docs/README.md).

![Support desk](docs/screenshots/05_angry_customer.png)

![Agent flow](docs/images/agent_flow.png)

## Run it

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/), open and running, and a free [Gemini API key](https://aistudio.google.com/apikey).

1. Copy `.env.example` to `.env` and fill in the three values. Never commit `.env`.
2. Start everything. The first build takes several minutes.

   ```
   docker compose up -d --build
   ```

| What | Address |
|---|---|
| Store page with the support chat | http://localhost:8511 |
| Support desk for staff (password in `.env`) | http://localhost:8511/admin |
| API documentation | http://localhost:8511/docs |
| MLflow (eval scores) | http://localhost:5010 |

Stop with `docker compose down`. Google may use free-tier prompts to improve its products, so do not enter real personal data.

## How it works

```
message -> hide private data -> check -> ORCHESTRATOR -> emotion agent -> knowledge agent (RAG)
                                  |            |               |          -> order tool (own orders only)
                                  |            |               |          -> reply agent -> reviewer -> customer
                                  +------------+---------------+--------------+--------------+
                                                               v
                                                    PERSON (support desk)
```

LangGraph runs the steps. The orchestrator agent decides what each message needs, and plain code decides when a person takes over.

### When does a person take over?

Always: the customer asks for a person (in chat or with the button), the AI is unavailable, or the AI has already replied 6 times.

Otherwise a risk score from 0 to 100 decides. At **60 or more** a person takes over.

| Found | Points |
|---|---|
| Anger level 2 / 3 / 4 / 5 | 5 / 20 / 45 / 70 |
| Still upset after the last reply | 20 |
| Legal threat, safety, fraud or privacy complaint | 60 |
| Answer not in the documents | 60 |
| Reply rejected by the reviewer agent | 60 |
| Looks like an attempt to trick the AI | 30 |

After a handoff the AI stays silent in that conversation. The support desk shows every chat live, highest risk first, with the reasons and what each agent did. Staff can also take over a chat the AI is handling.

## Evals

`evals/cases.yaml` is a hand-written exam. `evals/run_evals.py` gives it to the system, marks it with plain code, and saves the scores in MLflow.

| Task | Command |
|---|---|
| Full exam (about 180 Gemini calls; continues where it stopped) | `docker compose run --rm tools python -m evals.run_evals` |
| Second exam, never used for tuning (about 60 calls) | `docker compose run --rm tools python -m evals.run_evals --fresh` |
| Search only (free) | `docker compose run --rm tools python -m evals.run_evals --retrieval` |
| Tests (free, no key) | `docker compose run --rm tools python -m pytest` |

Scores and lessons: [phase 9](docs/phases/09_evals_and_monitoring.md). Every answer: `evals/results`.

## Security

| Risk | Protection |
|---|---|
| Prompt injection | The AI has no tool that can change anything. Customer text is marked as data, tricks raise the risk score, and a reviewer checks every reply |
| Seeing another customer's orders | The customer id comes from a signed token, never from the message or the LLM |
| Leaking private data | Card numbers, CNICs, phone numbers and emails are hidden before storing or sending |
| Leaking keys | Keys live in `.env`, which Git ignores |
| Abuse and cost | Limits on message length, messages per minute and Gemini calls per day |
| Made-up answers | Replies must come from the documents. If not, a person answers |

The customer sign-in is a demo without passwords. A real shop would need real accounts.

## Project layout

```
docs/              the project guide in 10 phases, and diagrams
config/            settings and versioned prompts
data/              fictional policies, customers and orders
evals/             exam cases and the harness
web/               store page with chat, and the support desk (HTML, CSS, JavaScript)
src/support_agents/
  graph.py         orchestration (LangGraph)
  agents.py        orchestrator, emotion, reply and reviewer agents
  risk.py          risk score
  rag.py tools.py  policy search and order lookup
  security.py      private data, tricks, limits, tokens
  llm.py           the only file that talks to Gemini
  service.py store.py api.py   conversation logic, database, FastAPI
tests/             pytest tests with a stand-in for Gemini
```

## Photos and font

Free-licence sources are listed in [`web/images/CREDITS.md`](web/images/CREDITS.md).

## AI disclosure

Claude (Anthropic) was used to help write the code, tests, data and documentation. Gemini (Google) is the LLM inside the product.
