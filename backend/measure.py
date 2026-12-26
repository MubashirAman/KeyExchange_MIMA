"""Run from backend/. Measure library calls only, using fresh pairs."""

import json, platform, statistics, time
from pathlib import Path
import cryptography
from services import crypto as c

count = 50
rows = []
for method in ["DH-2048"]:
    gen, exchange = [], []
    other = c.generate(method)
    peer = other.public_key()
    for i in range(count + 3):
        t0 = time.perf_counter_ns()
        private = c.generate(method)
        t1 = time.perf_counter_ns()
        value = c.agree(method, private, peer)
        t2 = time.perf_counter_ns()
        assert value == c.agree(method, other, private.public_key())
        if i >= 3:
            gen.append((t1 - t0) / 1e6)
            exchange.append((t2 - t1) / 1e6)
    rows.append(
        dict(
            method=method,
            public_bytes=len(c.public(private)),
            shared_bytes=len(value),
            keygen_ms=round(statistics.mean(gen), 6),
            agreement_ms=round(statistics.mean(exchange), 6),
        )
    )
out = dict(
    runs=count,
    warmup=3,
    system=platform.system() + " " + platform.machine(),
    python=platform.python_version(),
    pyca=cryptography.__version__,
    rows=rows,
)
print(json.dumps(out, indent=2))
Path("../frontend/public/performance.json").write_text(json.dumps(out, indent=2))
