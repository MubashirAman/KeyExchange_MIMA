"""Library-backed operations for a closed, in-process classroom model."""

import hashlib
import json
import os
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import dh, ed25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

# RFC 3526 section 3, group 14. Fixed public parameters, never generated on launch.
P = int(
    "".join(
        """
FFFFFFFF FFFFFFFF C90FDAA2 2168C234 C4C6628B 80DC1CD1
29024E08 8A67CC74 020BBEA6 3B139B22 514A0879 8E3404DD
EF9519B3 CD3A431B 302B0A6D F25F1437 4FE1356D 6D51C245
E485B576 625E7EC6 F44C42E9 A637ED6B 0BFF5CB6 F406B7ED
EE386BFB 5A899FA5 AE9F2411 7C4B1FE6 49286651 ECE45B3D
C2007CB8 A163BF05 98DA4836 1C55D39A 69163FA8 FD24CF5F
83655D23 DCA3AD96 1C62F356 208552BB 9ED52907 7096966D
670C354E 4ABC9804 F1746C08 CA18217C 32905E46 2E36CE3B
E39E772C 180E8603 9B2783A2 EC07A28F B5C55DF0 6F4C52C9
DE2BCBF6 95581718 3995497C EA956AE5 15D22618 98FA0510
15728E5A 8AACAA68 FFFFFFFF FFFFFFFF
""".split()
    ),
    16,
)
Q = (P - 1) // 2
PARAMS = dh.DHParameterNumbers(P, 2, Q).parameters()
# Pins belong to fixed simulator roles, not to user-entered display labels.
IDENTITY = {role: ed25519.Ed25519PrivateKey.generate() for role in ("Alice", "Bob")}
TRUST = {role: k.public_key() for role, k in IDENTITY.items()}


def generate(method):
    if method == "DH-2048":
        return PARAMS.generate_private_key()
    if method == "Ed25519":
        return ed25519.Ed25519PrivateKey.generate()
    raise ValueError("Unsupported algorithm")


def public(key):
    pub = key.public_key()
    if isinstance(pub, dh.DHPublicKey):
        return pub.public_numbers().y.to_bytes(256, "big")
    return pub.public_bytes_raw()


def decode(method, raw):
    if method == "DH-2048":
        y = int.from_bytes(raw, "big")
        if len(raw) != 256 or not 2 <= y <= P - 2 or pow(y, Q, P) != 1:
            raise ValueError("Invalid group element")
        return dh.DHPublicNumbers(y, PARAMS.parameter_numbers()).public_key()
    raise ValueError("Invalid method")


def agree(method, private, peer):
    return private.exchange(peer)


def fingerprint(value):
    h = hashlib.sha256(value).hexdigest()[:16]
    return " ".join(h[i : i + 4] for i in range(0, 16, 4))


def transcript(method, names, challenge, salt, a, b):
    fields = [
        "KX/1",
        method,
        "Ed25519",
        *names,
        challenge.hex(),
        salt.hex(),
        a.hex(),
        b.hex(),
    ]
    return json.dumps(fields, ensure_ascii=True, separators=(",", ":")).encode()


def sign(role, context):
    return IDENTITY[role].sign(role.encode() + b"\0" + context)


def verify(role, signature, context):
    TRUST[role].verify(signature, role.encode() + b"\0" + context)


def derive(secret, salt, info):
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=info).derive(
        secret
    )


def encrypt(key, text, aad):
    nonce = os.urandom(12)
    return nonce, AESGCM(key).encrypt(nonce, text.encode("utf-8"), aad)


def decrypt(key, nonce, body, aad):
    return AESGCM(key).decrypt(nonce, body, aad).decode("utf-8")
