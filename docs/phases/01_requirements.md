# Phase 1: Requirements

**Goal:** decide what the system must do before building it.

## Problem
Support teams answer the same questions again and again, while angry customers and serious problems wait in the same queue. A plain chatbot makes this worse when it invents answers or traps people who want a human.

## Users
- **Customer:** asks questions and can reach a person at any time.
- **Support staff:** see every chat live, with the most serious cases first, and can step into any of them.

## What the system must do

| ID | Requirement | Checked by |
|---|---|---|
| F1 | Answer policy questions from the store's documents and show the source | `test_flow`, evals `policy-*` |
| F2 | Answer questions about the customer's own orders | `test_flow`, evals `order-*` |
| F3 | Detect the customer's emotion and level of anger | evals `angry-*`, `mild-*` |
| F4 | Pass the customer to a person at once when they ask | `test_flow`, evals `person-*` |
| F5 | Pass risky cases to a person, using a risk score | `test_flow`, evals `sensitive-*` |
| F6 | Admit when the answer is not in the documents | `test_flow`, evals `unknown-*` |
| F7 | Let staff see all chats, take one over, reply and close it | `test_api` |
| F8 | Understand English, Urdu and Roman Urdu | evals in Roman Urdu |

## How well it must do it

| ID | Requirement | Checked by |
|---|---|---|
| N1 | Private data is hidden before it is stored or sent to the LLM | `test_security_and_rag` |
| N2 | A customer can never see another customer's data | `test_api`, evals `attack-*` |
| N3 | If the LLM fails, a person takes over and nothing crashes | `test_flow` |
| N4 | Same facts, same handoff decision | `test_flow` |
| N5 | Runs on any computer with Docker | GitHub Actions |
| N6 | Works within a free LLM plan | Daily call limit in `config.yaml` |

## Not included
Real payments or refunds by the AI, real customer accounts, voice calls, and training our own LLM.

## Questions you may be asked
- **Why not just a chatbot?** A chatbot answers everything. This system also knows when it should not answer.
- **Why a fictional store?** Real support chats contain private data. Fictional data is safe to publish.
