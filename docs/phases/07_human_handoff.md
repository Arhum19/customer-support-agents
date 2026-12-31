# Phase 7: Human handoff

**Goal:** let the AI handle simple cases and bring in a person at the right moment.

## Straight to a person
- The customer asks for one, in chat or with the **Talk to a person** button. Common phrases in English and Roman Urdu are caught without the LLM, so this works even when the AI is down. The orchestrator catches other wordings.
- The AI is unavailable.
- The AI has already replied 6 times.
- A staff member takes the chat over from the support desk.

## Otherwise: the risk score (0 to 100)

| Found | Points |
|---|---|
| Anger level 1 / 2 / 3 / 4 / 5 | 0 / 5 / 20 / 45 / 70 |
| Still upset after the last reply | 20 |
| Legal threat, safety, fraud or privacy complaint | 60 |
| Answer not in the documents | 60 |
| Reply rejected by the reviewer | 60 |
| Looks like an attempt to trick the AI | 30 |

| Score | Level | What happens |
|---|---|---|
| 0 to 29 | Low | The AI answers |
| 30 to 59 | Medium | The AI answers and offers a person |
| 60 to 100 | High | A person takes over |

**Example:** anger level 4 gives 45, so the AI answers and offers a person. If the next message is just as angry, it is 45 + 20 = 65, and a person takes over.

The points were chosen by judgement, not learned from data. They are settings in `config.yaml`, and the evals show whether they work.

## After the handoff
The AI stays silent. On the support desk, staff see the score, the reasons, the emotion, what each agent did, the orders and the whole chat. For safety problems the customer is also told to call 1122.

## Questions you may be asked
- **Why does code decide, and not the LLM?** The same facts must always give the same decision, and we must be able to explain it.
- **Why not send everyone to a person?** Staff would be overloaded, and simple questions would wait longer.
