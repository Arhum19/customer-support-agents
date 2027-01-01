import pytest
from fastapi.testclient import TestClient

from support_agents import api


@pytest.fixture
def client(cfg, llm, monkeypatch):
    monkeypatch.setenv("STAFF_PASSWORD", "staff-test")
    monkeypatch.setattr(api, "CFG", cfg)
    original = api.SupportService
    monkeypatch.setattr(api, "SupportService", lambda c: original(c, llm))
    with TestClient(api.app, raise_server_exceptions=False) as c:
        yield c


def sign_in(client, customer="C001"):
    token = client.post("/demo/login", json={"customer_id": customer}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    return headers, client.post("/conversations", headers=headers).json()["id"]


def staff_sign_in(client):
    token = client.post("/staff/login", json={"password": "staff-test"}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_full_story_from_question_to_closed_case(client, llm):
    headers, cid = sign_in(client)
    staff = staff_sign_in(client)
    reply = client.post(f"/conversations/{cid}/messages", headers=headers, json={"text": "Return window?"}).json()
    assert reply["status"] == "ai"
    assert "risk" not in reply and set(reply["messages"][-1]["details"]) == {"sources", "risk_level"}
    assert client.post(f"/conversations/{cid}/human", headers=headers).json()["status"] == "waiting"
    seen_by_staff = client.get(f"/staff/conversations/{cid}", headers=staff).json()
    assert seen_by_staff["orders"] and seen_by_staff["customer"] == "Ayesha (demo)"
    client.post(f"/staff/conversations/{cid}/reply", headers=staff, json={"text": "Hi, I am Omar."})
    seen = client.get(f"/conversations/{cid}", headers=headers).json()
    assert seen["status"] == "human" and seen["messages"][-1]["sender"] == "person"
    client.post(f"/staff/conversations/{cid}/close", headers=staff)
    assert client.post(f"/conversations/{cid}/messages", headers=headers, json={"text": "hi"}).status_code == 409


def test_staff_see_every_chat_with_waiting_ones_first(client, llm):
    staff = staff_sign_in(client)
    a, calm = sign_in(client, "C001")
    b, urgent = sign_in(client, "C002")
    _, empty = sign_in(client, "C003")
    client.post(f"/conversations/{urgent}/human", headers=b)
    client.post(f"/conversations/{calm}/messages", headers=a, json={"text": "Return window?"})
    chats = client.get("/staff/conversations", headers=staff).json()
    ids = [c["id"] for c in chats]
    assert ids.index(urgent) < ids.index(calm) and empty not in ids  # chats without a message are left out
    assert next(c for c in chats if c["id"] == calm)["last_text"] == "You have 14 days."
    work = client.get(f"/staff/conversations/{calm}", headers=staff).json()["messages"][-1]["details"]["work"]
    assert work["steps"][-1] == "review" and work["risk"] == 0


def test_staff_can_take_over_a_chat_from_the_ai(client, llm):
    headers, cid = sign_in(client)
    staff = staff_sign_in(client)
    client.post(f"/conversations/{cid}/messages", headers=headers, json={"text": "Return window?"})
    assert client.post(f"/staff/conversations/{cid}/reply", headers=staff, json={"text": "hi"}).status_code == 409
    assert client.post(f"/staff/conversations/{cid}/takeover", headers=staff).json()["status"] == "human"
    calls = len(llm.calls)
    after = client.post(f"/conversations/{cid}/messages", headers=headers, json={"text": "hello?"}).json()
    assert after["messages"][-1]["sender"] == "customer" and len(llm.calls) == calls  # the AI stayed silent


def test_customer_can_follow_the_steps_while_waiting(client, llm, monkeypatch):
    headers, cid = sign_in(client)
    other, _ = sign_in(client, "C002")
    seen, original = [], llm.generate

    def watch(agent, *rest):
        seen.append(client.get(f"/conversations/{cid}/progress", headers=headers).json()["steps"])
        assert client.get(f"/conversations/{cid}/progress", headers=other).status_code == 404
        return original(agent, *rest)

    monkeypatch.setattr(llm, "generate", watch)
    client.post(f"/conversations/{cid}/messages", headers=headers, json={"text": "Return window?"})
    assert seen[0] == ["check", "plan"] and seen[-1] == ["check", "plan", "emotion", "knowledge", "orders", "reply", "review"]
    assert client.get(f"/conversations/{cid}/progress", headers=headers).json() == {"steps": []}  # finished


def test_customers_cannot_read_each_others_conversations(client):
    _, cid = sign_in(client, "C001")
    other, _ = sign_in(client, "C002")
    assert client.get(f"/conversations/{cid}", headers=other).status_code == 404
    assert client.get(f"/conversations/{cid}").status_code == 401


def test_staff_pages_need_a_staff_sign_in(client, monkeypatch):
    customer, cid = sign_in(client)
    for headers in ({}, customer, {"Authorization": "Bearer staff:9999999999.fake"}):
        assert client.get("/staff/conversations", headers=headers).status_code == 401
        assert client.post(f"/staff/conversations/{cid}/takeover", headers=headers).status_code == 401
    staff = staff_sign_in(client)
    assert client.get("/conversations/" + cid, headers=staff).status_code == 401  # nor the other way round
    now = api.time.time()
    monkeypatch.setattr(api.time, "time", lambda: now + 9 * 3600)
    assert client.get("/staff/conversations", headers=staff).status_code == 401  # expired


def test_password_guessing_is_blocked(client):
    codes = [client.post("/staff/login", json={"password": "guess"}).status_code for _ in range(6)]
    assert codes == [401] * 5 + [429]
    assert client.post("/staff/login", json={"password": "staff-test"}).status_code == 429  # guessing right is too late


@pytest.mark.parametrize("path", ["/", "/admin", "/static/chat.js", "/static/admin.js", "/static/style.css", "/static/shop.js", "/static/thinking.js", "/static/theme.js",
                                  "/static/fonts/bricolage.woff2", *(f"/static/images/{n}.webp" for n in
                                                                     ("headphones", "kettle", "shoes", "kurta", "phone-case"))])
def test_web_pages_load_with_a_strict_content_policy(client, path):
    response = client.get(path)
    assert response.status_code == 200 and "default-src 'self'" in response.headers["content-security-policy"]


@pytest.mark.parametrize("text", ["", "   ", "x" * 1001])
def test_empty_and_too_long_messages_are_rejected(client, text):
    headers, cid = sign_in(client)
    assert client.post(f"/conversations/{cid}/messages", headers=headers, json={"text": text}).status_code == 422


def test_too_many_messages_are_stopped(client, cfg):
    headers, cid = sign_in(client)
    client.post(f"/conversations/{cid}/human", headers=headers)
    codes = [client.post(f"/conversations/{cid}/messages", headers=headers, json={"text": "hi"}).status_code
             for _ in range(cfg["limits"]["messages_per_minute"] + 1)]
    assert codes[0] == 200 and codes[-1] == 429


def test_unexpected_error_hides_details(client, llm, monkeypatch):
    headers, cid = sign_in(client)
    monkeypatch.setattr(llm, "generate", lambda *a: 1 / 0)
    response = client.post(f"/conversations/{cid}/messages", headers=headers, json={"text": "hi"})
    assert response.status_code == 500 and "division" not in response.text
