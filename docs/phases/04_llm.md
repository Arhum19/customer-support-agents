# Phase 4: LLM

**Goal:** use a language model safely, cheaply and in one place.

- **Model:** Gemini `gemini-3.5-flash-lite`, on the free plan. The name is a setting in `config.yaml`.
- **One door:** only `llm.py` talks to Gemini. Changing to another provider means changing one file.
- **Fixed answer shape:** every agent must reply in JSON with set fields. An answer in the wrong shape is tried again and never used.
- **Limits:** 30-second timeout, up to 2 retries, and at most 400 calls a day.
- **Failure plan:** if Gemini cannot answer, the customer goes to a person.
- **Prompts are versioned** in `config/prompts.yaml`, separate from the code.

## Add the key
1. Create a free key at https://aistudio.google.com/apikey
2. Put it in `.env` after `GEMINI_API_KEY=`
3. Run `docker compose up -d`

Google may use free-plan prompts to improve its products. This is acceptable here only because all our data is fictional.

## Questions you may be asked
- **Why temperature 0.2?** Low temperature gives steady, factual answers. Support does not need creativity.
- **Why not train your own model?** It needs far more data and computing power, and policies change often. With RAG, a changed document is enough.
