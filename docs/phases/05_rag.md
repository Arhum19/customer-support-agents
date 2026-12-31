# Phase 5: RAG

**Goal:** make the AI answer from our documents and not from its own memory.

RAG means Retrieval-Augmented Generation: first find the right text, then write the answer from it.

1. **Split:** each policy section is one piece.
2. **Embed:** a small model, all-MiniLM-L6-v2, turns each piece into numbers that represent its meaning. It runs inside Docker, free of charge.
3. **Store:** ChromaDB keeps these numbers.
4. **Search:** the customer's own words and the orchestrator's English search phrase are both turned into numbers, and the 5 closest sections are returned. Sections with a similarity below 0.20 are dropped.
5. **Answer:** the reply agent may use only those sections and must name them.

## How search was improved

| Version | Found the right section |
|---|---|
| Customer's words only, limit 0.30 | 18 of 20 |
| Customer's words only, limit 0.20 | 19 of 20 |
| Full system, with the English search phrase | 20 of 20 |

The first limit was too strict. "My kettle arrived broken" matched the right section with 0.29 and was dropped, while unrelated text such as "cricket world cup winner" scored 0.16 or less. A limit of 0.20 separates the two. The last miss was a question in Roman Urdu, which the English search phrase solves.

## Check it
`docker compose run --rm tools python -m evals.run_evals --retrieval`

## Questions you may be asked
- **What is an embedding?** A list of numbers that represents meaning. Similar sentences get similar numbers.
- **Does RAG stop all made-up answers?** No, it reduces them. That is why a reviewer agent also checks each reply.
