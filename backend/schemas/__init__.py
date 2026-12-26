"""Typed contract. No raw key material enters the simulator."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

Method = Literal["DH-2048"]
Actor = Literal["Alice", "Bob", "Network", "Mallory"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class Request(Strict):
    scenario: Literal["S1", "S3", "S5"] = "S1"
    method: Method = "DH-2048"
    attack: bool = False
    authenticated: bool = False
    alice: str = Field("Alice", pattern=r"^[a-zA-Z][a-zA-Z0-9 _-]{0,15}$")
    bob: str = Field("Bob", pattern=r"^[a-zA-Z][a-zA-Z0-9 _-]{0,15}$")
    message: str = Field("Meet at the library at 4 pm.", min_length=1, max_length=240)
    replacement: str | None = Field(None, min_length=1, max_length=240)

    @model_validator(mode="after")
    def validate_labels(self):
        if len({self.alice.lower(), self.bob.lower(), "mallory", "network"}) != 4:
            raise ValueError("Choose distinct names other than Mallory or Network.")
        return self


class KeyRequest(Strict):
    method: Literal["DH-2048", "Ed25519"] = "DH-2048"


class Validation(Strict):
    method: Method = "DH-2048"
    public_key: str = Field(
        min_length=2, max_length=512, pattern="^[a-fA-F0-9]+$"
    )


class Step(BaseModel):
    index: int
    title: str
    actor: Actor
    action: str
    explanation: str
    operation: str
    data: dict[str, str]
    note: str
    status: Literal["info", "success", "warning", "attack", "blocked"]
    to: Actor | None = None
    packet: str | None = None
    keys: dict[str, dict[str, str]]


class Run(BaseModel):
    id: str
    created: str
    scenario: str
    method: Method
    attack: bool
    authenticated: bool
    alice: str
    bob: str
    test: str | None
    status: Literal["secure", "compromised", "blocked"]
    reason: str
    steps: list[Step]
    delivery: dict[str, str] | None = None


class ErrorDetail(BaseModel):
    code: int
    message: str


class ErrorBody(BaseModel):
    error: ErrorDetail


class Health(BaseModel):
    status: str
    database: str
    module: str


class Summary(BaseModel):
    id: str
    created: str
    scenario: str
    method: Method
    status: str


class History(BaseModel):
    items: list[Summary]


class PublicKey(BaseModel):
    method: str
    kind: str
    public_key: str
    fingerprint: str


class CheckedKey(BaseModel):
    method: Method
    valid: bool
    fingerprint: str


class Pair(BaseModel):
    unsigned: Run
    signed: Run
