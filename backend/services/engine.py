"""Build a timeline from real operations on locally generated objects.

Only the display model leaves simulate(). The three roles have no sockets,
external peers, routing controls, or imports of other people's session data.
"""

from datetime import datetime, timezone
import os
from uuid import uuid4
from cryptography.exceptions import InvalidSignature
from schemas import Request, Run, Step
from . import crypto as c

A, B, M, N = "Alice", "Bob", "Mallory", "Network"


def short(raw):
    h = raw.hex()
    return h[:16] + "…" + h[-8:]


def settings(r):
    mode = r.scenario
    return r.method, mode in ("S3", "S5"), mode == "S5"


def simulate(r: Request) -> Run:
    method, attack, auth = settings(r)
    sid = str(uuid4())
    steps = []
    panels = {A: {}, B: {}, M: {}}
    names = (r.alice, r.bob)
    salt = os.urandom(32)
    challenge = os.urandom(16)
    info = f"KX/1 | {method} | {'signed' if auth else 'unsigned'} | Alice to Bob | AES-256-GCM"
    aad = challenge + info.encode()

    def add(
        actor,
        title,
        action,
        explanation,
        operation,
        note,
        status="info",
        data=None,
        to=None,
        packet=None,
    ):
        steps.append(
            Step(
                index=len(steps) + 1,
                title=title,
                actor=actor,
                action=action,
                explanation=explanation,
                operation=operation,
                note=note,
                status=status,
                data=data or {},
                to=to,
                packet=packet,
                keys={k: v.copy() for k, v in panels.items()},
            )
        )

    def finish(status, reason, delivery=None):
        add(
            N,
            "Exchange stopped" if status == "blocked" else "Review the result",
            "result",
            reason,
            {
                "blocked": "Abort before key derivation",
                "secure": "Alice = Bob",
                "compromised": "Alice ≠ Bob",
            }[status],
            "A fingerprint only helps compare keys. Identity requires a trusted verification key.",
            {"blocked": "blocked", "secure": "success", "compromised": "attack"}[
                status
            ],
        )
        return Run(
            id=sid,
            created=datetime.now(timezone.utc).isoformat(),
            scenario=r.scenario,
            method=method,
            attack=attack,
            authenticated=auth,
            alice=r.alice,
            bob=r.bob,
            test=None,
            status=status,
            reason=reason,
            steps=steps,
            delivery=delivery,
        )

    add(
        N,
        "Agree on the settings",
        "setup",
        "Both roles use the same group, a fresh challenge and a public salt.",
        method + " → HKDF-SHA256 → AES-256-GCM",
        "The challenge distinguishes this run. The salt is public.",
        data={"Challenge": challenge.hex(), "Salt": salt.hex(), "HKDF info": info},
    )
    if auth:
        for actor in (A, B):
            panels[actor]["Identity"] = c.fingerprint(c.public(c.IDENTITY[actor]))
        add(
            N,
            "Check the trust anchors",
            "trust",
            "The lab pins each role’s Ed25519 verification key before any messages move.",
            "Trust store → Alice and Bob",
            "Trusting an identity key delivered over the same unverified channel would defeat this check.",
            data={i: c.public(c.IDENTITY[i]).hex() for i in (A, B)},
        )
    private = {}
    wire = {}
    for actor in [A, B, M, "second"] if attack else [A, B]:
        private[actor] = c.generate(method)
        wire[actor] = c.public(private[actor])
    for actor in (A, B):
        panels[actor]["Public"] = short(wire[actor])
        add(
            actor,
            "Generate an ephemeral pair",
            "generate",
            "Create a fresh private key in memory and calculate its public share.",
            "DH-2048",
            "Only the public share may travel. The private value stays inside this run.",
            data={"Public key": wire[actor].hex(), "Bytes": str(len(wire[actor]))},
        )
    for actor, other in [(A, B), (B, A)]:
        add(
            actor,
            "Send a public share",
            "send",
            "Offer the public share to the other role across the simulated channel.",
            "Send public bytes",
            "A share by itself makes no claim about who sent it.",
            "warning" if not auth else "info",
            {"Public": short(wire[actor])},
            M if attack else other,
            "Public key",
        )
    if attack:
        for actor, other in [(A, B), (B, A)]:
            substitute = wire["second" if actor == A else M]
            panels[M]["To " + other] = short(substitute)
            add(
                M,
                "Replace the share for " + other,
                "swap",
                "The middle role keeps the original public value and supplies a different, locally generated share.",
                "Original share → replacement",
                "A well-formed point or group element can belong to the wrong party.",
                "attack",
                {
                    "Received": short(wire[actor]),
                    "Forwarded": short(substitute),
                    "Replacement public": substitute.hex(),
                },
                other,
                "Substitute key",
            )

    peer_a = wire[M] if attack else wire[B]
    peer_b = wire["second"] if attack else wire[A]
    def view(x, y):
        return c.transcript(method, names, challenge, salt, x, y)

    views = {A: view(wire[A], peer_a), B: view(peer_b, wire[B])}
    if auth:
        signatures = {}
        for actor, other in ((A, B), (B, A)):
            context = views[actor]
            sig = c.sign(actor, context)
            signatures[actor] = sig
            add(
                actor,
                "Send transcript signature",
                "sign",
                "Sign both public keys and the exchange details.",
                "Ed25519.sign(role ‖ transcript)",
                "The receiver must verify its own view against the pre-trusted key.",
                "info",
                {"Signature": sig.hex(), "Transcript ID": c.fingerprint(context)},
                other,
                "Signature",
            )
        failed = []
        for actor, other in ((B, A), (A, B)):
            try:
                c.verify(other, signatures[other], views[actor])
                good = True
            except InvalidSignature:
                good = False
                failed.append(actor)
            add(
                actor,
                "Signature verified" if good else "Signature rejected",
                "verify",
                (
                    "The signed data matches the receiver’s transcript."
                    if good
                    else "The signature does not verify with the pinned identity and this transcript."
                ),
                "Ed25519.verify(signature, local view)",
                "Both checks must pass before either role accepts a session key.",
                "success" if good else "blocked",
                {"Peer": other, "Local transcript": c.fingerprint(views[actor])},
            )
        if failed:
            return finish(
                "blocked",
                "Signature verification failed. No session key was accepted and no message was encrypted.",
            )
    else:
        add(
            N,
            "No identity check",
            "unsigned",
            "Both roles accept the public values without a signature.",
            "Peer identity = unverified",
            "Agreement alone cannot tell Alice who owns a received share.",
            "warning",
        )

    def session(actor, raw):
        secret = c.agree(method, private[actor], c.decode(method, raw))
        return c.derive(secret, salt, info.encode())

    ka, kb = session(A, peer_a), session(B, peer_b)
    for actor, key in ((A, ka), (B, kb)):
        panels[actor]["Session"] = c.fingerprint(key)
        add(
            actor,
            "Derive the session key",
            "derive",
            "Combine the local private key with the received public value. HKDF derives a 32-byte key from that agreement.",
            "Derive the shared key",
            "Only a short SHA-256 fingerprint is displayed. The raw agreement and derived key stay in memory.",
            "success",
            {"Key ID": c.fingerprint(key), "Salt": salt.hex(), "HKDF info": info},
        )
    if attack:
        left, right = session(M, wire[A]), session("second", wire[B])
        if not (left == ka and right == kb and ka != kb):
            raise RuntimeError("Unexpected pair relationships")
        panels[M].update(
            {"With Alice": c.fingerprint(left), "With Bob": c.fingerprint(right)}
        )
        add(
            M,
            "Two different agreements",
            "match",
            "The middle role is a legitimate endpoint of each separate agreement. Alice and Bob have different keys.",
            "K(A,M) ≠ K(M,B)",
            "No private key was guessed. Neither side checked its peer’s identity.",
            "attack",
            {"Alice link": c.fingerprint(left), "Bob link": c.fingerprint(right)},
        )
    elif ka != kb:
        raise RuntimeError("Unexpected agreement mismatch")
    else:
        add(
            N,
            "Matching fingerprints",
            "match",
            "Both independently derived keys are equal. The simulator compared their full bytes.",
            "K(A) = K(B)",
            "A matching display fingerprint is a teaching aid, not proof of identity.",
            "success",
        )
    nonce, body = c.encrypt(ka, r.message, aad)

    def visible():
        return {
            "Nonce": nonce.hex(),
            "Ciphertext": body[:-16].hex(),
            "GCM tag": body[-16:].hex(),
        }

    add(
        A,
        "Seal the message",
        "encrypt",
        "Encrypt the sample with a fresh 96-bit nonce. GCM authenticates the ciphertext and the session context.",
        "AES-256-GCM.encrypt(K, nonce, text, AAD)",
        "The tag authenticates the message under this particular key.",
        "info",
        visible(),
        M if attack else B,
        "Ciphertext",
    )
    delivery = {"sent": r.message}
    if attack:
        read = c.decrypt(left, nonce, body, aad)
        delivery["read"] = read
        add(
            M,
            "Read the first message",
            "read",
            "The first link accepts its own tag. The middle role can read the classroom sample.",
            "AES-GCM.decrypt(K(A,M), …)",
            "This is a simulated endpoint using its own key.",
            "attack",
        )
        outgoing = r.replacement or read
        nonce, body = c.encrypt(right, outgoing, aad)
        add(
            M,
            "Seal for the second link",
            "relay",
            "The middle role "
            + ("changes the text" if outgoing != read else "keeps the text")
            + " and encrypts it under the other session key.",
            "AES-GCM.encrypt(K(M,B), fresh nonce, …)",
            "A valid second tag cannot prove what the original sender wrote.",
            "attack",
            visible(),
            B,
            "New ciphertext",
        )
    delivery["received"] = c.decrypt(kb, nonce, body, aad)
    add(
        B,
        "Open the message",
        "receive",
        "Bob verifies the tag with his local key before displaying the text.",
        "AES-GCM.decrypt(K, nonce, ciphertext + tag, AAD)",
        "The tag protects one link. Check the identity bound to that link.",
        "warning" if attack else "success",
    )
    if attack:
        return finish(
            "compromised",
            "Alice and Bob each share a different key with Mallory. The middle role could read the message.",
            delivery,
        )
    return finish(
        "secure",
        (
            "Both signatures verified and the decrypted message matched."
            if auth
            else "Keys matched in this honest run. Identities remain unverified and substitution is possible."
        ),
        delivery,
    )
