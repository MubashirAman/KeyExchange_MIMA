import json, os, pytest
from httpx import ASGITransport, AsyncClient
from cryptography.exceptions import InvalidSignature, InvalidTag
from sqlalchemy import inspect, select
from models import Simulation
from app.main import create_app
from app.database import connect
from services.engine import simulate
from services import crypto as c
from schemas import Request

methods = ["DH-2048"]


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(tmp_path):
    app = create_app("sqlite:///" + str(tmp_path / "runs.db"))
    async with app.router.lifespan_context(app):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://localhost/api/"
        ) as q:
            q.engine = app.state.engine
            yield q


@pytest.mark.parametrize("m", methods)
def test_agreement_and_two_pairs(m):
    a, b, l, r = [c.generate(m) for _ in range(4)]

    def key(x, y):
        return c.agree(m, x, c.decode(m, c.public(y)))

    assert key(a, b) == key(b, a)
    assert key(a, l) == key(l, a) != key(r, b) == key(b, r)


@pytest.mark.parametrize("m", methods)
@pytest.mark.parametrize("s", ["S1", "S3", "S5"])
def test_run(s, m):
    result = simulate(
        Request(method=m, scenario=s, message="سلام hello", replacement="modified")
    )
    assert [x.index for x in result.steps] == list(range(1, len(result.steps) + 1))
    actions = [step.action for step in result.steps]
    start = actions.index("generate")
    assert actions[start:start+4] == ["generate", "generate", "send", "send"]
    if s != "S1":
        assert actions[start+4:start+6] == ["swap", "swap"]
    end = result.steps[-1].keys
    if s == "S5":
        assert [x.status for x in result.steps if x.action == "verify"] == ["blocked", "blocked"]
        assert result.status == "blocked" and result.delivery is None
        assert not any(x.action in ("derive", "encrypt") for x in result.steps)
    elif s == "S3":
        assert (
            result.status == "compromised" and result.delivery["received"] == "modified"
        )
        assert result.delivery["sent"] == result.delivery["read"]
        assert (
            end["Alice"]["Session"]
            == end["Mallory"]["With Alice"]
            != end["Mallory"]["With Bob"]
            == end["Bob"]["Session"]
        )
        assert len({x.data["Nonce"] for x in result.steps if "Nonce" in x.data}) == 2
    else:
        assert result.status == "secure" and result.delivery["received"] == "سلام hello"
        assert end["Alice"]["Session"] == end["Bob"]["Session"]
    assert result.steps[0].keys["Alice"] == {}


def test_complete_message_values():
    message = "Long sample " * 15 + "end"
    run = simulate(Request(scenario="S3", message=message))
    assert run.delivery == {"sent": message, "read": message, "received": message}
    values = [step.data["Ciphertext"] for step in run.steps if step.action in ("encrypt", "relay")]
    assert len(set(values)) == 2
    assert all(len(bytes.fromhex(value)) == len(message.encode()) for value in values)


def test_sign_and_derive():
    msg = b"public teaching data"
    sig = c.sign("Alice", msg)
    c.verify("Alice", sig, msg)
    with pytest.raises(InvalidSignature):
        c.verify("Alice", sig, msg + b"!")
    with pytest.raises(InvalidSignature):
        c.verify("Bob", sig, msg)
    secret = os.urandom(32)
    k = c.derive(secret, b"salt", b"context")
    assert (
        k
        == c.derive(secret, b"salt", b"context")
        != c.derive(secret, b"salt", b"other")
    )
    assert k != c.derive(secret, b"other", b"context") and len(k) == 32
    n, body = c.encrypt(k, "test", msg)
    assert len(n) == 12 and n != c.encrypt(k, "test", msg)[0]
    with pytest.raises(InvalidTag):
        c.decrypt(k, n, body[:-1] + bytes([body[-1] ^ 1]), msg)
    with pytest.raises(InvalidTag):
        c.decrypt(k, n, body, msg + b"?")


def test_key_parsing():
    assert len(c.public(c.generate("Ed25519"))) == 32
    for bad in [0, 1, c.P - 1, c.P - 2]:
        with pytest.raises(ValueError):
            c.decode("DH-2048", bad.to_bytes(256, "big"))
    with pytest.raises(ValueError):
        c.generate("unknown")
    with pytest.raises(ValueError):
        c.decode("unknown", b"")


@pytest.mark.anyio
async def test_routes(client):
    assert (await client.get("health")).json()["database"] == "sqlite"
    for route, mode in [
        ("exchange/dh", "S1"),
        ("mitm/run", "S3"),
        ("authenticated/run", "S5"),
        ("message/encrypt-demo", "S1"),
    ]:
        response = await client.post(route, json={})
        assert response.status_code == 200 and response.json()["scenario"] == mode
    assert (await client.post("authenticated/run", json={"attack": True})).json()[
        "status"
    ] == "blocked"
    assert (await client.post("simulations", json={"attack": True})).json()[
        "scenario"
    ] == "S3"
    assert (await client.get("compare")).json()["signed"]["status"] == "blocked"
    for method in methods + ["Ed25519"]:
        k = (await client.post("keys/generate", json={"method": method})).json()
        assert set(k) == {"kind", "method", "public_key", "fingerprint"}
        if method != "Ed25519":
            assert (
                await client.post(
                    "validate", json={"method": method, "public_key": k["public_key"]}
                )
            ).json()["valid"]


@pytest.mark.anyio
async def test_privacy(client):
    secret = "ONE-OFF-MESSAGE"
    x = (
        await client.post(
            "simulations",
            json={"scenario": "S3", "message": secret, "replacement": "UNIQUE-RELAY"},
        )
    ).json()
    for link in ["simulations", "simulations/" + x["id"], "report/" + x["id"]]:
        res = await client.get(link)
        assert (
            res.status_code == 200
            and secret not in res.text
            and "UNIQUE-RELAY" not in res.text
        )
    with client.engine.connect() as cn:
        assert secret not in str(cn.execute(select(Simulation.record)).scalar())
        assert set(inspect(cn).get_table_names()) == {"kx_version", "kx_runs"}
    assert set((await client.get("simulations")).json()["items"][0]) == {
        "id",
        "created",
        "method",
        "scenario",
        "status",
    }


@pytest.mark.anyio
async def test_errors(client):
    for body in [
        {"method": "RSA"},
        {"scenario": "S9"},
        {"message": "a" * 241},
        {"alice": "Bob"},
        {"attack": 1},
        {"message": " "},
        {"secret": "do not echo"},
    ]:
        r = await client.post("simulations", json=body)
        assert (
            r.status_code == 422 and "error" in r.json() and "do not echo" not in r.text
        )
    assert (await client.post("simulations", content=b"bad")).status_code == 415
    assert (
        await client.post("simulations", json={"a": "x" * 20000})
    ).status_code == 413
    assert (
        await client.post(
            "simulations", json={}, headers={"sec-fetch-site": "cross-site"}
        )
    ).status_code == 403
    assert (
        await client.get("report/00000000-0000-0000-0000-000000000000")
    ).status_code == 404
    for value in ("abcd", "not hex", "00" * 32):
        assert (
            await client.post("validate", json={"public_key": value})
        ).status_code == 422


@pytest.mark.anyio
async def test_limit(client, monkeypatch):
    monkeypatch.setattr("routers.api.LIMIT", 1)
    assert (await client.post("keys/generate", json={})).status_code == 200
    assert (await client.post("keys/generate", json={})).status_code == 429


def test_fallback():
    assert connect("postgresql://127.0.0.1:1/unused").dialect.name == "sqlite"
