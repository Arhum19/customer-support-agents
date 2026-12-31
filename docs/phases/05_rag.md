# Phase 5: RAG

**Goal:** make the AI answer from our documents and not from its own memory.

RAG means Retrieval-Augmented Generation: first find the right text, then write the answer from it.

1. **Split:** each policy section is one piece.
2. **Embed:** a small model, all-MiniLM-L6-v2, turns each piece into numbers that represent its meaning. It runs inside Docker, free of charge.
3. **Store:** ChromaDB keeps these numbers.
4. **Search:** the question is turned into numbers too, and the 4 closest sections are returned. Sections with a similarity below 0.30 are dropped.
5. **Answer:** the reply agent may use only those sections and must name them.

## Result so far
With the customers' own words, search found the right section for 18 of 20 questions (90%). The two misses:

| Question | Likely reason |
|---|---|
| "My kettle arrived broken. What should I do?" | No policy section uses similar words, so all scores were below 0.30 |
| "Kya main size change karwa sakta hun?" | The search model mainly understands English |

In the full system, the orchestrator first rewrites each question as a short English search phrase. This should help both, but it is not tested yet.

## Check it
`docker compose run --rm tools python -m evals.run_evals --retrieval`

## Questions you may be asked
- **What is an embedding?** A list of numbers that represents meaning. Similar sentences get similar numbers.
- **Does RAG stop all made-up answers?** No, it reduces them. That is why a reviewer agent also checks each reply.
