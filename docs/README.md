# Project guide: 10 phases

ShopNest Support is a multi-agent customer support system. AI agents answer from the store's own documents, and a person takes over when it matters.

| Phase | Topic | Built | Tested without a key | Tested with real Gemini |
|---|---|---|---|---|
| [1](phases/01_requirements.md) | Requirements | Yes | - | - |
| [2](phases/02_data_and_policies.md) | Data and policies | Yes | Yes | - |
| [3](phases/03_backend.md) | Backend | Yes | Yes | - |
| [4](phases/04_llm.md) | LLM | Yes | With a stand-in | **Pending** |
| [5](phases/05_rag.md) | RAG | Yes | Yes | **Pending** |
| [6](phases/06_agents_and_system_design.md) | AI agents and system design | Yes | With a stand-in | **Pending** |
| [7](phases/07_human_handoff.md) | Human handoff | Yes | Yes | **Pending** |
| [8](phases/08_ai_security.md) | AI security | Yes | Yes | **Pending** |
| [9](phases/09_evals_and_monitoring.md) | Evals and monitoring | Yes | Search only | **Pending** |
| [10](phases/10_deployment_and_submission.md) | Deployment and submission | Runs locally | Yes | **Pending** |

The stand-in is a scripted replacement for Gemini, used by the tests. It proves that the code around the LLM works. It does not prove that Gemini answers well; the evals in phase 9 do that.

![System architecture](images/architecture.png)
