"""FastAPI backend.  Run with:  uvicorn support_agents.api:app"""
import hmac
import json
import os
import secrets
import time
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import ROOT, load_config
from .security import RateLimiter, make_token, mask_private_data, read_token
from .service import SupportService, log, setup_logging

CFG = load_config()
LIMITS = CFG["limits"]
WEB = ROOT / "web"
STAFF_HOURS = 8  # how long a staff sign-in lasts


class Login(BaseModel):
    customer_id: str = Field(max_length=20)


class StaffLogin(BaseModel):
    password: str = Field(max_length=200)


class Text(BaseModel):
    text: str = Field(min_length=1, max_length=LIMITS["max_message_chars"], pattern=r"\S")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(CFG["paths"]["logs"])
    app.state.service = SupportService(CFG)
    app.state.customers = json.loads(CFG["paths"]["customers"].read_text(encoding="utf-8"))
    app.state.secret = os.getenv("LOGIN_SECRET") or secrets.token_hex(32)
    app.state.staff_password = os.getenv("STAFF_PASSWORD", "")
    app.state.limiter = RateLimiter(LIMITS["messages_per_minute"])
    app.state.staff_failures = RateLimiter(5)
    log.info("startup model=%s ai_ready=%s knowledge=%s", CFG["llm"]["model"],
             app.state.service.llm.ready, app.state.service.knowledge.version)
    yield


app = FastAPI(title="ShopNest Support Agents", version="1.0.0", lifespan=lifespan)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    log.error("unexpected_error path=%s", request.url.path, exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Something went wrong. Please try again."})


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if not request.url.path.startswith(("/docs", "/openapi")):  # the API docs page loads its own scripts
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
    if request.url.path.startswith(("/conversations", "/staff")):
        response.headers["Cache-Control"] = "no-store"
    else:
        response.headers["Cache-Control"] = "no-cache"
    return response


# ---- who is calling ----
def customer(request: Request, authorization: Annotated[str, Header()] = "") -> str:
    customer_id = read_token(authorization.removeprefix("Bearer "), request.app.state.secret)
    if customer_id not in request.app.state.customers:
        raise HTTPException(401, "Please sign in")
    return customer_id


def staff(request: Request, authorization: Annotated[str, Header()] = "") -> None:
    role, _, expires = (read_token(authorization.removeprefix("Bearer "), request.app.state.secret) or "").partition(":")
    if role != "staff" or int(expires) < time.time():
        raise HTTPException(401, "Please sign in as staff")


def own_conversation(conversation_id: str, request: Request, customer_id: Annotated[str, Depends(customer)]) -> dict:
    found = request.app.state.service.store.get(conversation_id)
    if found is None or found["customer_id"] != customer_id:  # same answer, so ids cannot be guessed
        raise HTTPException(404, "Conversation not found")
    return found


Own = Annotated[dict, Depends(own_conversation)]


def for_customer(conversation: dict) -> dict:
    """Customers do not see the risk score, its reasons, or the agents' work."""
    messages = [{**m, "details": {k: v for k, v in m["details"].items() if k in ("sources", "risk_level")}}
                for m in conversation["messages"]]
    return {"id": conversation["id"], "status": conversation["status"], "messages": messages}


# ---- customer ----
@app.get("/health")
def health(request: Request):
    return {"status": "ok", "ai_ready": request.app.state.service.llm.ready}


@app.get("/demo/customers")
def demo_customers(request: Request):
    return request.app.state.customers


@app.post("/demo/login")
def demo_login(body: Login, request: Request):
    """Demo only: a real shop would check a password here."""
    if body.customer_id not in request.app.state.customers:
        raise HTTPException(404, "Unknown customer")
    return {"token": make_token(body.customer_id, request.app.state.secret)}


@app.post("/conversations", status_code=201)
def start(request: Request, customer_id: Annotated[str, Depends(customer)]):
    store = request.app.state.service.store
    return for_customer(store.get(store.create(customer_id)))


@app.get("/conversations/{conversation_id}")
def read(conversation: Own):
    return for_customer(conversation)


@app.get("/conversations/{conversation_id}/progress")
def progress(conversation: Own, request: Request):
    """The steps started for the message being answered now. Kept in memory; it costs no LLM call."""
    return {"steps": list(request.app.state.service.progress.get(conversation["id"], []))}


@app.post("/conversations/{conversation_id}/messages")
def send(body: Text, conversation: Own, request: Request):
    if conversation["status"] == "closed":
        raise HTTPException(409, "This conversation is closed. Please start a new one.")
    if not request.app.state.limiter.allow(conversation["customer_id"]):
        raise HTTPException(429, "Too many messages. Please wait a minute.")
    service = request.app.state.service
    service.send(conversation, body.text)
    return for_customer(service.store.get(conversation["id"]))


@app.post("/conversations/{conversation_id}/human")
def talk_to_person(conversation: Own, request: Request):
    service = request.app.state.service
    service.customer_wants_person(conversation)
    return for_customer(service.store.get(conversation["id"]))


# ---- staff ----
@app.post("/staff/login")
def staff_login(body: StaffLogin, request: Request):
    state = request.app.state
    if not state.staff_password:
        raise HTTPException(503, "STAFF_PASSWORD is not set")
    if state.staff_failures.is_full("staff"):  # checked first, so even a correct guess is refused
        raise HTTPException(429, "Too many wrong passwords. Wait a minute.")
    if not hmac.compare_digest(body.password.encode(), state.staff_password.encode()):
        state.staff_failures.allow("staff")
        raise HTTPException(401, "Wrong password")
    return {"token": make_token(f"staff:{int(time.time()) + STAFF_HOURS * 3600}", state.secret)}


def any_conversation(conversation_id: str, request: Request) -> dict:
    found = request.app.state.service.store.get(conversation_id)
    if found is None:
        raise HTTPException(404, "Conversation not found")
    return found


Any = Annotated[dict, Depends(any_conversation)]


def for_staff(conversation_id: str, request: Request) -> dict:
    service = request.app.state.service
    conversation = service.store.get(conversation_id)
    return {**conversation, "customer": request.app.state.customers[conversation["customer_id"]]["name"],
            "orders": service.graph.order_tool.for_customer(conversation["customer_id"])}


@app.get("/staff/conversations", dependencies=[Depends(staff)])
def staff_list(request: Request):
    customers = request.app.state.customers
    return [{**c, "customer": customers[c["customer_id"]]["name"]} for c in request.app.state.service.store.list_all()]


@app.get("/staff/conversations/{conversation_id}", dependencies=[Depends(staff)])
def staff_read(conversation: Any, request: Request):
    return for_staff(conversation["id"], request)


@app.post("/staff/conversations/{conversation_id}/takeover", dependencies=[Depends(staff)])
def staff_take_over(conversation: Any, request: Request):
    request.app.state.service.take_over(conversation)
    return for_staff(conversation["id"], request)


@app.post("/staff/conversations/{conversation_id}/reply", dependencies=[Depends(staff)])
def staff_reply(body: Text, conversation: Any, request: Request):
    if conversation["status"] == "ai":
        raise HTTPException(409, "The AI is handling this chat. Take it over first.")
    if conversation["status"] == "closed":
        raise HTTPException(409, "This conversation is closed")
    store = request.app.state.service.store
    store.add_message(conversation["id"], "person", mask_private_data(body.text.strip()))
    store.update(conversation["id"], status="human")
    return for_staff(conversation["id"], request)


@app.post("/staff/conversations/{conversation_id}/close", dependencies=[Depends(staff)])
def staff_close(conversation: Any, request: Request):
    request.app.state.service.store.update(conversation["id"], status="closed")
    log.info("closed conversation=%s", conversation["id"][:8])
    return for_staff(conversation["id"], request)


# ---- web pages ----
@app.get("/", include_in_schema=False)
def store_page():
    return FileResponse(WEB / "index.html")


@app.get("/admin", include_in_schema=False)
def admin_page():
    return FileResponse(WEB / "admin.html")


app.mount("/static", StaticFiles(directory=WEB), name="static")
