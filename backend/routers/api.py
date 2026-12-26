from collections import deque
import time
from threading import Lock
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request as HTTPRequest, Query
from fastapi.responses import JSONResponse
from sqlalchemy import text, select
from sqlalchemy.orm import Session
from schemas import Request, Validation, KeyRequest, Run, Method
from services import crypto as c
from services.engine import simulate
from models import Simulation

from schemas import ErrorBody, Health, History, PublicKey, CheckedKey, Pair

router = APIRouter(
    prefix="/api",
    responses={
        status: {"model": ErrorBody, "description": reason}
        for status, reason in {
            403: "Local requests only",
            404: "Unknown run",
            413: "Request too large or unbounded",
            415: "JSON required",
            422: "Invalid input",
            429: "Local quota exceeded",
            500: "Simulation failure",
            503: "Storage unavailable",
        }.items()
    },
)
LIMIT = 90


def session(request: HTTPRequest):
    with Session(request.app.state.engine) as db:
        yield db


def guard(request: HTTPRequest):
    """Local, process-wide rolling quota. Forwarded headers cannot reset it."""
    state = request.app.state
    with state.lock:
        now = time.monotonic()
        while state.hits and state.hits[0] <= now - 60:
            state.hits.popleft()
        if len(state.hits) >= LIMIT:
            raise HTTPException(
                429, "Simulation limit reached. Try again in one minute."
            )
        state.hits.append(now)


limited = [Depends(guard)]


def setup(app):
    app.state.lock = Lock()
    app.state.hits = deque()


def run(body, db, mode=None):
    if mode:
        body = body.model_copy(update={"scenario": mode})
    elif "scenario" not in body.model_fields_set:
        body = body.model_copy(update={"scenario": choose(body)})
    result = simulate(body)
    public = result.model_dump(mode="json", exclude={"delivery"})
    db.add(
        Simulation(
            id=result.id,
            created=result.created,
            scenario=result.scenario,
            method=result.method,
            status=result.status,
            record=public,
        )
    )
    db.commit()
    return result


def choose(body):
    if body.authenticated:
        return "S5"
    return "S3" if body.attack else "S1"


@router.get("/health", response_model=Health)
def health(db: Session = Depends(session)):
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "database": db.get_bind().dialect.name,
        "module": "KeyExchange",
    }


@router.post("/simulations", response_model=Run, dependencies=limited)
def create(body: Request, db: Session = Depends(session)):
    """An explicit preset takes priority. Otherwise compute it from toggles."""
    return run(body, db)


@router.get("/simulations", response_model=History)
def history(limit: int = Query(30, ge=1, le=100), db: Session = Depends(session)):
    cols = [
        Simulation.id,
        Simulation.created,
        Simulation.scenario,
        Simulation.method,
        Simulation.status,
    ]
    return {
        "items": [
            dict(x)
            for x in db.execute(
                select(*cols)
                .where(Simulation.method == "DH-2048", Simulation.scenario.in_(("S1", "S3", "S5")))
                .order_by(Simulation.created.desc())
                .limit(limit)
            ).mappings()
        ]
    }


def lookup(db, id):
    row = db.get(Simulation, str(id))
    if row is None or row.method != "DH-2048" or row.scenario not in ("S1", "S3", "S5"):
        raise HTTPException(404, "Simulation not found.")
    return row.record


@router.get("/simulations/{id}", response_model=Run)
def retrieve(id: UUID, db: Session = Depends(session)):
    """Saved public timeline without live message text."""
    return lookup(db, id)


@router.get("/report/{id}", response_model=Run)
def report(id: UUID, db: Session = Depends(session)):
    return JSONResponse(
        lookup(db, id),
        headers={
            "Content-Disposition": f'attachment; filename="keyexchange-{id}.json"'
        },
    )


@router.post("/keys/generate", response_model=PublicKey, dependencies=limited)
def key(body: KeyRequest):
    """Return only the public half. Ed25519 selects the simulator signing identity."""
    role = "identity" if body.method == "Ed25519" else "ephemeral"
    k = c.IDENTITY["Alice"] if role == "identity" else c.generate(body.method)
    pub = c.public(k)
    return {
        "method": body.method,
        "kind": role,
        "public_key": pub.hex(),
        "fingerprint": c.fingerprint(pub),
    }


@router.post("/exchange/dh", response_model=Run, dependencies=limited)
def dh(body: Request, db: Session = Depends(session)):
    return run(body, db, "S1")


@router.post("/mitm/run", response_model=Run, dependencies=limited)
def roleplay(body: Request, db: Session = Depends(session)):
    """Closed three-role fixture. No external peers."""
    return run(body, db, "S3")


@router.post("/authenticated/run", response_model=Run, dependencies=limited)
def authenticated(body: Request, db: Session = Depends(session)):
    return run(body, db, "S5")


@router.post("/message/encrypt-demo", response_model=Run, dependencies=limited)
def message(body: Request, db: Session = Depends(session)):
    """Run a fresh exchange and message demonstration in one call."""
    return run(body, db, choose(body))


@router.post("/validate", response_model=CheckedKey, dependencies=limited)
def validation(body: Validation, db: Session = Depends(session)):
    try:
        raw = bytes.fromhex(body.public_key)
        c.decode(body.method, raw)
    except ValueError:
        raise HTTPException(422, "Invalid public key for this method.") from None
    return {"valid": True, "method": body.method, "fingerprint": c.fingerprint(raw)}


@router.get(
    "/compare",
    response_model=Pair,
    response_model_exclude_none=True,
    dependencies=limited,
)
def compare(method: Method = "DH-2048"):
    """Ephemeral pair of runs. Comparison does not change history."""
    return {
        k: simulate(Request(method=method, scenario=s)).model_dump(exclude={"delivery"})
        for k, s in [("unsigned", "S3"), ("signed", "S5")]
    }
