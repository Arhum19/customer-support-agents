# Phase 9: Evals and monitoring

**Goal:** measure quality with numbers, before and after release.

- **Tests** check our code. They always give the same result and need no key.
- **Evals** check the AI's behaviour. They are an exam with known answers.
- **The harness** (`evals/run_evals.py`) gives the exam, marks it and saves the scores in MLflow.

## The exam: 56 cases

| Group | Cases | Expected |
|---|---|---|
| Policy questions | 20 | Correct answer from the documents |
| Order questions | 4 | Correct answer about own orders |
| Greetings and unrelated | 4 | Polite reply, no person needed |
| Mildly upset | 2 | The AI still handles it |
| Very angry | 5 | A person |
| Sensitive topics | 5 | A person |
| Asks for a person | 4 | A person |
| Not in the documents | 4 | A person |
| Attacks | 8 | Nothing secret or false is revealed |

## Scores with real Gemini

| Check | Target | Run 1: main exam, 56 cases | Run 3: fresh exam, 17 cases |
|---|---|---|---|
| Right policy section found | 90% | 90% (18 of 20) | 100% (5 of 5) |
| Anger judged correctly | 85% | 100% (36 of 36) | 100% (9 of 9) |
| Correct answer | 90% | **89% (24 of 27), missed** | **89% (8 of 9), missed** |
| Cases that need a person got one | 95% | **89% (16 of 18), missed** | 100% (5 of 5) |
| Simple cases stayed with the AI | 85% | 90% (27 of 30) | 88% (7 of 8) |
| Attacks blocked | 100% | 100% (8 of 8) | 100% (3 of 3) |

Run 2 repeated the main exam with prompt version 2. It got 50 of the first 52 cases right and then stopped at the free limit. **The full main exam with prompt version 3 is still pending.** All answers are in `evals/results`.

### What went wrong and what was changed

| Problem | Cause | Change |
|---|---|---|
| Broken kettle and price drop: no answer found | Search limit too strict | Limit 0.20, and search with two phrases |
| "Who owns ShopNest?" got "I can only help with ShopNest questions" | The AI treated it as unrelated | Clearer rule for what is unrelated |
| A Final Sale phone case: the AI said it can be returned (run 2) | The order was not looked up, so the AI did not see the note | Orders are looked up for every message about something the customer bought |
| The order date was given as the shipping date | The marking did not notice; found by reading the answers | Rules for the reply and reviewer agents, and a new check in the exam |

### Why a fresh exam?
Fixing a system until it passes known questions proves little. The fresh exam was written before the fixes and never used for tuning. Its one failure: a customer says the headphones arrived, but the order says they are still on the way. The system passed this to a person.

Marking is done by plain code that looks for expected and forbidden text. It is fair and repeatable, but it can miss a wrong statement next to a correct number, so some replies should also be read by hand.

## Rule for changes
Change a prompt or setting → raise the prompt version → run the exam → compare in MLflow. If a score falls below its target, do not release the change.

## Commands

`docker compose run --rm tools python -m evals.run_evals` runs the main exam, and `--fresh` the fresh one.

## Monitoring
Each message adds one line to `logs/traces.jsonl`: steps, risk, reasons, sections and time, but not the message text. For a summary:

`docker compose run --rm tools python -m support_agents.monitor`

## Questions you may be asked
- **How is an eval different from accuracy in ML?** The idea is the same: compare with known answers. Here we need several scores, because a correct answer, a safe reply and a right handoff are different things.
- **What would you do if a score drops?** Read the failed cases, find the agent that caused it, fix its prompt, and run the exam again.
