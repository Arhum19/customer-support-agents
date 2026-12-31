# Phase 10: Deployment and submission

**Goal:** run the system anywhere and hand it in.

## Run it locally
1. Open Docker Desktop.
2. Copy `.env.example` to `.env` and fill it in.
3. Run `docker compose up -d --build`
4. Open http://localhost:8511 for the store and http://localhost:8511/admin for the support desk

Docker starts two services: the app (8511) and MLflow (5010).

## Automatic checks
On every push, GitHub Actions builds the image, runs all tests and checks the search score. It needs no API key.

## Still to do

| Task | Needs |
|---|---|
| Final run of the main exam | Free calls of a new day |
| Implementation and testing report | Final exam scores |
| Video, 3 to 5 minutes | A working demo |
| Online hosting (optional) | A hosting account; use paid Gemini or fictional data only |

## Before a demo
- Keep 20 to 30 seconds between messages. One message uses about 4 calls, and the free plan limits calls per minute.
- The daily limit starts again at midnight Pacific time, 1 pm in Pakistan (noon in summer).

## Video plan
1. The architecture diagram: what the system does (30 seconds)
2. A calm question answered with its source
3. A furious customer: a person takes over, shown live on the support desk
4. The **Talk to a person** button
5. An attack that fails
6. The eval scores in MLflow

## Questions you may be asked
- **Why Docker?** The same versions run on my laptop, on yours and on a server.
- **What would you change for real use?** Real accounts, PostgreSQL, HTTPS, a paid LLM plan and alerts.
