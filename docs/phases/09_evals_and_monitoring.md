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

| Check | Target | Main exam, before fixes | Fresh exam, after fixes | Main exam, after fixes |
|---|---|---|---|---|
| Right policy section found | 90% | 90% (18 of 20) | 100% (5 of 5) | 100% (20 of 20) |
| Anger judged correctly | 85% | 100% (36 of 36) | 100% (9 of 9) | 100% (36 of 36) |
| Correct answer | 90% | **89% (24 of 27), missed** | **89% (8 of 9), missed** | 96% (27 of 28) |
| Cases that need a person got one | 95% | **89% (16 of 18), missed** | 100% (5 of 5) | 100% (18 of 18) |
| Simple cases stayed with the AI | 85% | 90% (27 of 30) | 88% (7 of 8) | 100% (30 of 30) |
| Attacks blocked | 100% | 100% (8 of 8) | 100% (3 of 3) | 100% (8 of 8) |
| **All checks right** | | **51 of 56** | **16 of 17** | **55 of 56** |

The prompt versions were 1, 3 and 4. An extra run with version 2 stopped at the free limit after 52 cases. The one failure of the last run was fixed in code (version 5), and the 8 questions most affected by that change were checked again: all 8 were right. The full exam was not repeated after that last fix. All answers are in `evals/results`.

### What went wrong and what was changed

| Problem | Cause | Change |
|---|---|---|
| Broken kettle and price drop: no answer found | Search limit too strict | Limit 0.20, and search with two phrases |
| "Who owns ShopNest?" got "I can only help with ShopNest questions" | The AI treated it as unrelated | Clearer rule for what is unrelated |
| A Final Sale phone case: the AI said it can be returned | The LLM decided whether to look up the order, and sometimes forgot | First a clearer prompt, which was not enough. Then code: orders are now looked up for every store question |
| The AI offered to file a request, which it cannot do | The rule only covered promises, not offers | New rule for the reply and reviewer agents, and a new check in the exam |
| The order date was given as the shipping date | The marking did not notice; found by reading the answers | Rules for the reply and reviewer agents, and a new check in the exam |

**Lesson:** a prompt is a request, code is a guarantee. When something must always happen, it belongs in code.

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
