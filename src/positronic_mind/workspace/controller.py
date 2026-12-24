"""Workspace controller: competition, delivery, selection and execution over the store."""

import json
import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace

from positronic_mind.workspace.store import (
    ERROR_PATH,
    POST,
    QUARANTINE_PATH,
    RecordEntry,
    RejectionError,
    Store,
)

Write = tuple[str, str, Mapping[str, object]]
Module = Callable[[tuple[RecordEntry, ...]], Iterable[Write]]


@dataclass(frozen=True, slots=True)
class ModuleState:
    inbox: tuple[RecordEntry, ...]
    ticks_unread: int
    consecutive_failures: int
    quarantined: bool


@dataclass(slots=True)
class _Slot:
    module: Module
    inbox: list[RecordEntry] = field(default_factory=list)
    ticks_unread: int = 0
    failures: int = 0
    quarantined: bool = False


def _with_content(entry: RecordEntry, content_json: str) -> RecordEntry:
    message = replace(entry.message, content=json.loads(content_json))
    return RecordEntry(entry.path, message)


class Controller:
    def __init__(
        self,
        store: Store,
        *,
        max_modules_per_tick: int = 3,
        age_weight: float = 0.1,
        quarantine_after: int = 3,
        max_inbox: int = 64,
    ) -> None:
        if not max_modules_per_tick >= 1:
            raise RejectionError(f"max_modules_per_tick must be >= 1, got {max_modules_per_tick}")
        if not (math.isfinite(age_weight) and age_weight >= 0.0):
            raise RejectionError(f"age_weight must be finite and >= 0.0, got {age_weight}")
        if not quarantine_after >= 0:
            raise RejectionError(f"quarantine_after must be >= 0, got {quarantine_after}")
        if not max_inbox >= 0:
            raise RejectionError(f"max_inbox must be >= 0, got {max_inbox}")
        self._store = store
        self._max_modules_per_tick = max_modules_per_tick
        self._age_weight = age_weight
        self._quarantine_after = quarantine_after
        self._max_inbox = max_inbox
        self._slots: dict[str, _Slot] = {}
        self._won: set[int] = set()

    def register(
        self, name: str, module: Module, writes: Iterable[str], subscribes: Iterable[str]
    ) -> None:
        self._store.register_module(name, writes, subscribes)
        slot = self._slots.get(name)
        if slot is None:
            self._slots[name] = _Slot(module)
            return
        slot.module = module
        slot.failures = 0
        slot.quarantined = False
        if not self._unread(name, slot):
            slot.ticks_unread = 0

    def tick(self) -> None:
        snapshot = self._store.candidates
        unwon = [(i, entry) for i, entry in enumerate(snapshot) if i not in self._won]
        if unwon:
            index, winner = min(
                unwon,
                key=lambda item: (-item[1].message.salience, item[1].message.timestamp, item[0]),
            )
            self._won.add(index)
            content_json = json.dumps(winner.message.content)
            for name, slot in self._slots.items():
                if self._max_inbox > 0 and len(slot.inbox) >= self._max_inbox:
                    self._drop_one(name, slot)
                slot.inbox.append(_with_content(winner, content_json))
            for name, slot in self._slots.items():
                if not self._unread(name, slot):
                    slot.ticks_unread = 0

        executed: set[str] = set()
        for name in self._select():
            slot = self._slots[name]
            entries = tuple(slot.inbox)
            slot.inbox.clear()
            slot.ticks_unread = 0
            executed.add(name)
            try:
                writes = [(path, action, payload) for path, action, payload in slot.module(entries)]
                for path, action, payload in writes:
                    self._store.write(name, path, action, payload)
            except Exception as exc:  # noqa: BLE001 - R17: any module failure is recorded
                self._record_failure(name, slot, exc)
            else:
                slot.failures = 0

        for name, slot in self._slots.items():
            if name in executed:
                continue
            slot.ticks_unread = slot.ticks_unread + 1 if self._unread(name, slot) else 0

    def state(self, name: str) -> ModuleState:
        slot = self._slots[name]
        inbox = tuple(_with_content(e, json.dumps(e.message.content)) for e in slot.inbox)
        return ModuleState(inbox, slot.ticks_unread, slot.failures, slot.quarantined)

    def _record_failure(self, name: str, slot: _Slot, exc: Exception) -> None:
        try:
            text = str(exc)
        except Exception:  # noqa: BLE001 - R57: str(exc) may raise anything
            text = "<unprintable>"
        self._store.engine_write(
            ERROR_PATH,
            POST,
            {
                "content": {"module": name, "error": type(exc).__name__, "message": text},
                "confidence": 1.0,
                "salience": 0.0,
            },
        )
        slot.failures += 1
        if self._quarantine_after > 0 and slot.failures >= self._quarantine_after:
            slot.quarantined = True
            self._store.engine_write(
                QUARANTINE_PATH,
                POST,
                {
                    "content": {"module": name, "consecutive_failures": slot.failures},
                    "confidence": 1.0,
                    "salience": 0.0,
                },
            )

    def _unread(self, name: str, slot: _Slot) -> list[RecordEntry]:
        subscribes = self._store.modules[name].subscribes
        return [entry for entry in slot.inbox if entry.path in subscribes]

    def _drop_one(self, name: str, slot: _Slot) -> None:
        subscribes = self._store.modules[name].subscribes
        for i, entry in enumerate(slot.inbox):
            if entry.path not in subscribes:
                del slot.inbox[i]
                return
        del slot.inbox[0]

    def _select(self) -> list[str]:
        ranked: list[tuple[float, float, int, str]] = []
        for index, (name, slot) in enumerate(self._slots.items()):
            if slot.quarantined:
                continue
            unread = self._unread(name, slot)
            if not unread:
                continue
            best = min(unread, key=lambda e: (-e.message.salience, e.message.timestamp))
            aged = best.message.salience + self._age_weight * slot.ticks_unread
            ranked.append((-aged, best.message.timestamp, index, name))
        ranked.sort()
        return [name for *_, name in ranked[: self._max_modules_per_tick]]
