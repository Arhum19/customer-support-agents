# Phase 6: AI agents and system design

**Goal:** split the work between small specialists and control the order.

![Agent flow](../images/agent_flow.png)

| Agent | Question it answers | Uses the LLM |
|---|---|---|
| Orchestrator | What does the customer want, and which steps are needed? | Yes |
| Emotion | How does the customer feel, and how angry are they (1 to 5)? | Yes |
| Knowledge | Which policy sections fit? | No, search only |
| Order tool | What are this customer's orders? | No, reads a file |
| Reply | What is the answer, using only the found facts? | Yes |
| Reviewer | Is every fact supported, and is the reply safe? | Yes |

LangGraph connects the steps. After each step it checks whether to continue or pass the case to a person. A normal question uses 4 LLM calls. A very angry customer uses only 2, because no reply is written.

## Division of work
- **The LLM** handles language: understanding, emotion and writing.
- **Plain code** handles rules: who sees which order, the risk score and the handoff.

A wrong guess by the LLM can then cause a poor answer, but it cannot break an access rule.

## Questions you may be asked
- **Why several agents and not one prompt?** Each one is simpler, can be tested alone, and the reviewer can catch the reply agent's mistakes.
- **What does LangGraph do?** It holds the shared state and decides which step runs next.
- **What is the downside?** More LLM calls, so replies are slower and use more of the free limit.
