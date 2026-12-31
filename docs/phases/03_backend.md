# Phase 3: Backend

**Goal:** a server that stores conversations and controls who can see what.

| File | Job |
|---|---|
| `api.py` | FastAPI: receives requests and checks who is asking |
| `service.py` | Decides what happens to each message |
| `store.py` | Saves conversations and messages in SQLite |

## A conversation has one status

`ai` (AI answers) → `waiting` (a person is needed) → `human` (a person is handling it) → `closed`

Staff can also move a chat straight from `ai` to `human` by taking it over.

Once a conversation leaves `ai`, the AI never answers in it again.

## Main requests

| Request | Who | Purpose |
|---|---|---|
| `POST /conversations` | Customer | Start a chat |
| `POST /conversations/{id}/messages` | Customer | Send a message |
| `POST /conversations/{id}/human` | Customer | Ask for a person |
| `POST /staff/login` | Staff | Sign in for 8 hours |
| `GET /staff/conversations` | Staff | Every chat, waiting ones first |
| `POST /staff/conversations/{id}/takeover` | Staff | Take a chat from the AI |
| `POST /staff/conversations/{id}/reply` | Staff | Answer the customer |

## Web pages

| Page | Address | Files |
|---|---|---|
| Store with the chat window | `/` | `web/index.html`, `web/chat.js` |
| Support desk | `/admin` | `web/admin.html`, `web/admin.js` |

Both ask the backend for news every 3 seconds. They use plain HTML, CSS and JavaScript, so there is nothing extra to install or build.

## Check it
Open http://localhost:8511/docs, or run `docker compose run --rm tools python -m pytest tests/test_api.py`.

## Questions you may be asked
- **Why FastAPI?** It checks the shape of every request and creates the API documentation by itself.
- **Why SQLite?** It is one file and needs no server, which suits a demo. A busy shop would need PostgreSQL.
- **Why not React?** Two small pages do not need it. Plain JavaScript loads faster and has fewer parts that can break.
- **Why ask every 3 seconds and not use WebSockets?** It is simpler and enough for a demo. With many users, WebSockets would send fewer requests.
