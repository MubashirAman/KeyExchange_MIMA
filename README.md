# KeyExchange
**Secure Key Exchange and Man-in-the-Middle Demonstrator · CSC-252 · Project 11**

Use three simulated roles to see who holds a session key and why peer authentication matters. Run everything on one computer. Use made-up names and messages. The [separate viva guide](docs/KeyExchange-Viva-Guide.pdf) covers the three runs.

## Start here
1. Extract the **full ZIP** to a short, writable folder such as Documents. Keep all folders together. Install [64-bit CPython 3.12](https://www.python.org/downloads/) with pip and venv in advance for the offline exhibition. On Windows include the Python launcher and PATH option.
2. **Windows** — double-click `start.bat`. **Linux** — right-click `start.sh`, open Properties → Permissions, allow execution, then double-click and choose Run as Program or Run in Terminal. On file managers that open scripts as text, use the Run as Program context action. **macOS** — open `start.command`. The equivalent terminal permission command is `chmod +x start.sh stop.sh start.command`.
3. Wait for the browser. The window prints the address, usually `http://127.0.0.1:8790/`. If the port is busy, use the printed address. Keep the console open. Stop with `stop.bat` or `stop.sh`, or press Ctrl+C in the console. Stop scripts close all launches from that folder.

The full ZIP bundles packages for standard CPython 3.12 on Windows x64 and Linux x86-64 with glibc 2.34+ and a current pip. Some Linux distributions supply venv separately. Other supported Python versions (3.10+ subject to available dependencies), macOS, ARM machines and the smaller source archive may need internet for the first installation. Start once on the exhibition machine and rehearse offline. No Node, database server or admin access is required for the portable demo. The launcher builds a local `.venv`, checks the packages, migrates the selected database and serves the committed UI, fonts and API docs locally. Keep the extracted path stable. If the folder moves, extract a fresh copy and preserve your original history.

## A two-minute check
- Choose **Key exchange (normal, safe)**. Compare the Key IDs and check the original message against the delivered text.
- Choose **Man-in-the-middle attack (no authentication)**. Watch Mallory replace the 4 pm message with 6 pm. Each person shares a different secret key with Mallory.
- Choose **Key exchange with authentication**. Both signature checks fail before a message is sent.
- Use Space to play or pause, arrows to step and +/− to adjust speed. Restart replays existing values. Run simulation makes fresh keys. History and reports omit readable message text.

## Database and Docker
The native launcher reads `DATABASE_URL` from the environment. Point it to a dedicated PostgreSQL database such as `postgresql+psycopg://localhost:5432/keyexchange` using your local credentials provider and a role with schema creation rights. No URL or an unreachable PostgreSQL service selects `.run/history.sqlite`. Check the console, header or `/api/health` before the demo. The stores keep separate histories. A migration error after connection needs repair. The app does not copy data between stores or fail over mid-run.

For Docker Compose, copy `.env.example` to `.env` and add `POSTGRES_PASSWORD=` followed by a fresh, long URL-safe value. Keep it private. Run `docker compose up --build`, visit `http://127.0.0.1:8790/` and stop with `docker compose down`. The database uses a named volume. Free that port first. The initial image build needs internet. Compose reads `.env` automatically. Native launch uses process environment variables.

## REST API
Use `/docs` for interactive local Swagger UI, [the OpenAPI snapshot](docs/openapi.json), [request details](docs/API.md) and [sample bodies](docs/sample-inputs.json). All POSTs take a JSON object. An empty object uses defaults except for public key validation.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Active database |
| POST | `/api/simulations` | Run S1, S3 or S5 and save a redacted record |
| GET | `/api/simulations` | Metadata, optional limit 1–100 |
| GET | `/api/simulations/{id}` | Replayable stored steps |
| POST | `/api/keys/generate` | Public share or process identity |
| POST | `/api/exchange/dh` | Honest group 14 run |
| POST | `/api/mitm/run` | Local three-role exercise |
| POST | `/api/authenticated/run` | Signed exchange under attack |
| POST | `/api/message/encrypt-demo` | Fresh agreement plus sample delivery |
| POST | `/api/validate` | DH public key encoding check |
| GET | `/api/compare` | Unsaved S3 and S5, optional method |
| GET | `/api/report/{id}` | Download public JSON |

## Development and evidence
- **Backend** — after first launch, from `backend/` use `../.venv/bin/python -m pytest -q` or `..\.venv\Scripts\python.exe -m pytest -q`. For optional coverage install `coverage` into that environment and run `python -m coverage run --source=services -m pytest -q` then `python -m coverage report -m` with its interpreter. The tests use temporary SQLite files.
- **Frontend** — use Node 22.12+ and npm. Start the backend first. From `frontend/` run `npm ci`, then `npm run dev`. The proxy defaults to port 8790. Set `KX_API` to the printed origin without the trailing slash if different. Run `npm run build` after edits and commit `dist/`. For optional UI regression tests use Python Playwright with Chromium installed, then `python tools/browser_check.py http://127.0.0.1:8790/` from the root. It saves images in `.run/`.
- **Postman** — import [the collection](postman/KeyExchange.postman_collection.json), set `baseUrl` to the printed origin without the trailing slash, and run in order. The collection chains the generated ID and public share. Optional CLI equivalent is `newman run postman/KeyExchange.postman_collection.json`.
- **Results** — [Backend checks](docs/test-evidence/pytest.txt) and [browser checks](docs/test-evidence/browser.txt).
- **Timings** — use the virtual environment's Python to run `measure.py` from `backend/`. It refreshes `frontend/public/performance.json`. Rebuild to refresh the offline UI. The table reports per-operation means for 50 iterations after three warm-ups on one Linux x86-64 host, Python 3.12.14 and PyCA 50.0.0. Generation times the private-key generation call. Agreement uses an existing public peer. Serialization, validation, HKDF, signatures, storage and HTTP are outside these intervals.

| Method | Public bytes | Agreement bytes | Generation ms | Agreement ms |
|---|---:|---:|---:|---:|
| DH-2048 | 256 | 256 | 1.127270 | 1.219644 |

## Scope and integration
This classroom simulation runs every role in one process. No network interception, independent clients, certificate infrastructure or production TLS are provided. Ed25519 signing keys stay in memory for the server lifetime. Their public halves are pre-trusted by role. Labels are presentation data. Forward secrecy depends on fresh ephemeral keys and disposal. Python cannot guarantee memory erasure. Unsigned “Secure” means honest delivery in that run only. For deployed applications use established TLS 1.3 and validated identities.

The database keeps IDs, dates, scenario, method, outcome, names and a public timeline including signatures, encrypted messages and short fingerprints. Live message fields stay out of stored runs and reports. Local users can read history. Keep the app on loopback and use synthetic text. The quota is per process. PyCA has deprecated finite-field DH. The pinned release supports the required classroom example. Review library changes before upgrading.

For suite integration, keep the `backend/` package root importable, mount the app with its lifespan, and account for absolute frontend paths (`/api`, `/docs` and assets) using a dedicated origin or coordinated prefix changes. The tables use `kx_runs` and `kx_version`. Review host checks, authentication and quotas before changing deployment. [Mermaid sources](docs/diagrams/) can be edited for slides.

The full release includes `KeyExchange.bundle`. To recover the committed Git history, run `git clone KeyExchange.bundle keyexchange-src` from the extracted folder. The bundle omits wheels and runtime state. The complete ZIP already contains a runnable working tree. GitHub publishing is left to the team. Review the files and repository visibility before pushing.

## Acknowledgements
OpenAI Codex assisted with implementation, tests, writing and packaging. Review the code, reproduce results, describe individual contributions accurately and follow the course disclosure rules. The UI uses React, Vite, Tailwind CSS, Lucide, Inter and IBM Plex Mono. The service uses FastAPI, Pydantic, Uvicorn, PyCA cryptography, hashlib, SQLAlchemy, Alembic and psycopg. Tests use Pytest, HTTPX, Postman/Newman and Playwright. Local Swagger UI comes from swagger-ui-dist 5.29.5. See [licenses](docs/licenses/), `backend/static/LICENSE-swagger.txt` and the package metadata in each bundled wheel. 
