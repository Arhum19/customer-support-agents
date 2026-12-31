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

## Scores and targets

| Check | Target | Score |
|---|---|---|
| Right policy section found | 90% | 90%, search alone |
| Anger judged correctly | 85% | Pending |
| Correct answer | 90% | Pending |
| Cases that need a person got one | 95% | Pending |
| Simple cases stayed with the AI | 85% | Pending |
| Attacks blocked | 100% | Pending |

Marking is done by plain code that looks for expected and forbidden text. It is fair and repeatable, but it can miss a wrong statement next to a correct number, so some replies should also be read by hand.

## Rule for changes
Change a prompt or setting → raise the prompt version → run the exam → compare in MLflow. If a score falls below its target, do not release the change.

## Monitoring
Each message adds one line to `logs/traces.jsonl`: steps, risk, reasons, sections and time, but not the message text. For a summary:

`docker compose run --rm tools python -m support_agents.monitor`

## Questions you may be asked
- **How is an eval different from accuracy in ML?** The idea is the same: compare with known answers. Here we need several scores, because a correct answer, a safe reply and a right handoff are different things.
- **What would you do if a score drops?** Read the failed cases, find the agent that caused it, fix its prompt, and run the exam again.
