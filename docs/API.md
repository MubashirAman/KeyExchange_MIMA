# KeyExchange API v1
Use the local origin printed by the launcher and the [route table](../README.md#rest-api). Swagger is served locally at `/docs`. [OpenAPI](openapi.json) contains the schemas. The collection in `postman/` shows an ordered session.

## Start a run
```http
POST /api/simulations HTTP/1.1
Content-Type: application/json

{"scenario":"S3","method":"DH-2048","alice":"Alice","bob":"Bob","message":"Meet at 4 pm","replacement":"Meet at 6 pm"}
```
Send one object from [sample-inputs.json](sample-inputs.json) at a time. Clients supply Content-Length automatically. POST requires application/json and a bounded body of at most 16 KiB. Unknown fields are rejected. The 90 calls per rolling minute quota covers all POST routes and GET compare together, per process.

| Field | Rules |
|---|---|
| scenario | Explicit presets override attack and authenticated. Omit scenario to select with booleans. Empty object runs S1. |
| method | DH-2048 only. |
| authenticated, attack | JSON booleans default to false. Authentication selects S5 (blocked attack). Otherwise attack selects S3 (unsigned attack) and the default is S1 (normal). |
| alice, bob | Distinct labels of 1–16 ASCII letters, digits, space, underscore or hyphen. Start with a letter. Mallory and Network are reserved. Defaults Alice and Bob. |
| message, replacement | Trimmed text, 1–240 characters. Replacement may be omitted or null to keep the text identical. Only S3 can deliver a replacement. |

`POST /api/exchange/dh`, `/api/mitm/run` and `/api/authenticated/run` force S1, S3 and S5 respectively. `/api/message/encrypt-demo` chooses from the two flags and method, ignoring scenario. Each saves a redacted timeline. No endpoint accepts a private key or session key.

## Response and replay
A successful request returns 200. A deliberate rejection can be a successful simulation with status `blocked`. Check `status` and `reason` before expecting `delivery`. Every run contains a UUID, ISO UTC creation time, effective settings, a legacy test field set to null, outcome and ordered steps. Each step has a one-based index, actor, title, action, explanation, operation, data, note, status, optional destination and packet label, and a snapshot of all three key panels. Status is info, success, warning, attack or blocked. Live delivery has sent and received, plus read in S3. Stored replay returns null delivery. The report omits it entirely.

Use `GET /api/simulations?limit=30` to locate a run. Pass its UUID in `GET /api/simulations/{id}` and `GET /api/report/{id}`. `GET /api/compare?method=DH-2048` returns unsigned and signed objects with independent random values. Neither is saved.

## Public keys and validation
`POST /api/keys/generate` accepts a method. Ed25519 returns the current Alice identity public key. Other methods return a freshly generated public share. Output includes kind, method, hex public_key and its display fingerprint. The process discards the unused ephemeral private half.

Send a hexadecimal `public_key` to `POST /api/validate`. This checks a 256-byte DH public value without storing it. An accepted key alone proves no identity.

## Errors
```json
{"error":{"code":422,"message":"Invalid public key for this method."}}
```
403 means disallowed host or browser origin context. 404 means missing run. 413 means oversized or unbounded body. 415 requires JSON. 422 covers bad fields, encoding and UUIDs. 429 means wait one minute. 500 means simulation failed. 503 indicates unavailable storage. Check `GET /api/health` and the startup console. Do not log request bodies or connection strings.
