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

## One message at a time

A customer may write several messages while the AI is still working. They wait in line, and each one is sent only after the one before it has its answer.

- **In the chat:** waiting messages have a dashed border and show their place in line. At most 5 can wait.
- **On the server:** each conversation has a lock, so the order holds even if the same chat is open in two tabs. Other customers are not held up.
- **When a person takes over:** the waiting messages go to the person, and the AI does not answer them.
- **If the connection is lost:** unsent messages go back into the text box.

This keeps answers in the right order, lets the AI read its own last answer, and spreads out the calls to Gemini.

## While the customer waits

The chat shows a changing word, such as "Untangling…", and a list of steps below it.

- **The words** are a fixed list in `web/thinking.js`. They only make the wait pleasant.
- **The steps are real.** LangGraph reports each step as it starts, and the chat asks for the list with `GET /conversations/{id}/progress`. For a greeting, for example, the steps for policies and orders do not appear.
- **No LLM calls are used for this.**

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
| Store with the chat window | `/` | `index.html`, `shop.js`, `chat.js` |
| Support desk | `/admin` | `admin.html`, `admin.js` |

The files are in `web/`. `style.css` and `common.js` are shared.

### Design
- **8px grid:** spaces are 4, 8, 16, 24, 32, 48, 64 or 96 pixels, and buttons are 32, 40 or 48 pixels high, so everything lines up.
- **Sides:** you are always on the right. In the shop that is the customer. On the support desk it is the AI and staff together, because they are one team.
- **Colour has a meaning:** teal is the store, amber means "watch this", and red means "a person is needed".
- **Example chat:** the store page plays a short scripted example of a handoff. It is labelled as an example and does not use the AI.
- **Photos** are saved in the project, so the demo does not depend on other websites. If one cannot load, an icon is shown. Sources and licences are in `web/images/CREDITS.md`.
- **For everyone:** light and dark mode, phone screens, keyboard use, and no animations for people who switch them off.

Both ask the backend for news every 3 seconds. They use plain HTML, CSS and JavaScript, so there is nothing extra to install or build.

## Check it
Open http://localhost:8511/docs, or run `docker compose run --rm tools python -m pytest tests/test_api.py`.

## Questions you may be asked
- **Why FastAPI?** It checks the shape of every request and creates the API documentation by itself.
- **Why SQLite?** It is one file and needs no server, which suits a demo. A busy shop would need PostgreSQL.
- **Why not React?** Two small pages do not need it. Plain JavaScript loads faster and has fewer parts that can break.
- **Why ask every 3 seconds and not use WebSockets?** It is simpler and enough for a demo. With many users, WebSockets would send fewer requests.
