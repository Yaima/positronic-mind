"""Workspace store: registered paths, module declarations, and the in-memory record."""

import json
import time
import types
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Final

Clock = Callable[[], float]

ERROR_PATH: Final = "workspace/error"
QUARANTINE_PATH: Final = "workspace/quarantine"
RESERVED_PATHS: Final = frozenset({ERROR_PATH, QUARANTINE_PATH})
ENGINE_SOURCE: Final = "engine"
POST: Final = "post"
PAYLOAD_FIELDS: Final = frozenset({"content", "confidence", "salience"})


class RejectionError(Exception):
    """Raised for every rejected write or registration."""


@dataclass(frozen=True, slots=True)
class Message:
    source: str
    content: object
    confidence: float
    salience: float
    timestamp: float


@dataclass(frozen=True, slots=True)
class RecordEntry:
    path: str
    message: Message


@dataclass(frozen=True, slots=True)
class _StoredEntry:
    path: str
    source: str
    content_json: str
    confidence: float
    salience: float
    timestamp: float


@dataclass(frozen=True, slots=True)
class ModuleRegistration:
    writes: frozenset[str]
    subscribes: frozenset[str]


class Store:
    def __init__(self, clock: Clock = time.time) -> None:
        self._clock = clock
        self._schemas: dict[str, frozenset[str]] = dict.fromkeys(RESERVED_PATHS, frozenset({POST}))
        self._modules: dict[str, ModuleRegistration] = {}
        self._record: list[_StoredEntry] = []

    def register_schema(self, path: str, actions: Iterable[str]) -> None:
        if path in RESERVED_PATHS:
            raise RejectionError(f"path {path!r} is reserved")
        if path in self._schemas:
            raise RejectionError(f"schema already registered for path {path!r}")
        self._schemas[path] = frozenset(actions)

    def register_module(self, name: str, writes: Iterable[str], subscribes: Iterable[str]) -> None:
        if name == ENGINE_SOURCE:
            raise RejectionError(f"module name {name!r} is reserved for the engine")
        self._modules[name] = ModuleRegistration(frozenset(writes), frozenset(subscribes))

    def write(self, module: str, path: str, action: str, payload: Mapping[str, object]) -> None:
        if path in RESERVED_PATHS:
            raise RejectionError(f"path {path!r} is reserved for the engine")
        registration = self._modules.get(module)
        if registration is None or path not in registration.writes:
            raise RejectionError(f"undeclared path {path!r} for module {module!r}")
        if path not in self._schemas:
            raise RejectionError(f"no schema registered for path {path!r}")
        self._accept(module, path, action, payload)

    def engine_write(self, path: str, action: str, payload: Mapping[str, object]) -> None:
        if path not in RESERVED_PATHS:
            raise RejectionError(f"engine write to non-reserved path {path!r}")
        self._accept(ENGINE_SOURCE, path, action, payload)

    def _accept(self, source: str, path: str, action: str, payload: Mapping[str, object]) -> None:
        _check_action(path, action, self._schemas[path])
        content_json, confidence, salience = _validate_payload(path, payload)
        timestamp = self._clock()
        self._record.append(
            _StoredEntry(path, source, content_json, confidence, salience, timestamp)
        )

    @property
    def schemas(self) -> Mapping[str, frozenset[str]]:
        return types.MappingProxyType(self._schemas)

    @property
    def modules(self) -> Mapping[str, ModuleRegistration]:
        return types.MappingProxyType(self._modules)

    @property
    def record(self) -> tuple[RecordEntry, ...]:
        return tuple(_decode(entry) for entry in self._record)

    @property
    def candidates(self) -> tuple[RecordEntry, ...]:
        return tuple(_decode(entry) for entry in self._record if entry.path not in RESERVED_PATHS)


def _check_action(path: str, action: str, actions: frozenset[str]) -> None:
    if action != POST:
        raise RejectionError(f"action {action!r} on {path!r}: only {POST!r} is accepted")
    if action not in actions:
        raise RejectionError(f"action {action!r} not declared for path {path!r}")


def _check_unit(path: str, name: str, value: object) -> float:
    if isinstance(value, bool):
        raise RejectionError(f"{name} on {path!r} must be a number, not bool")
    if not isinstance(value, (int, float)):
        raise RejectionError(f"{name} on {path!r} must be a number")
    if not 0 <= value <= 1:
        raise RejectionError(f"{name} on {path!r} must be in [0.0, 1.0]")
    return float(value)


def _check_str_keys(content: object) -> None:
    stack: list[object] = [content]
    while stack:
        value = stack.pop()
        if isinstance(value, dict):
            for key, item in value.items():
                if not isinstance(key, str):
                    raise TypeError(f"content key {key!r} is not a str")
                stack.append(item)
        elif isinstance(value, (list, tuple)):
            stack.extend(value)


def _validate_payload(path: str, payload: object) -> tuple[str, float, float]:
    if not isinstance(payload, Mapping) or set(payload) != PAYLOAD_FIELDS:
        raise RejectionError(f"payload on {path!r} must have exactly {sorted(PAYLOAD_FIELDS)}")
    confidence = _check_unit(path, "confidence", payload["confidence"])
    salience = _check_unit(path, "salience", payload["salience"])
    content = payload["content"]
    try:
        content_json = json.dumps(content, allow_nan=False)
        _check_str_keys(content)
        json.loads(content_json)
    except (TypeError, ValueError, RecursionError) as error:
        raise RejectionError(f"content on {path!r} is not strict JSON: {error}") from error
    return content_json, confidence, salience


def _decode(entry: _StoredEntry) -> RecordEntry:
    content: object = json.loads(entry.content_json)
    message = Message(entry.source, content, entry.confidence, entry.salience, entry.timestamp)
    return RecordEntry(entry.path, message)
