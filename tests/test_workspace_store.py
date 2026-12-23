import ast
import dataclasses
import inspect
import itertools
import sys
import time
from collections.abc import Callable
from pathlib import Path

import pytest

import positronic_mind.workspace as workspace_package
from positronic_mind.workspace import (
    ENGINE_SOURCE,
    ERROR_PATH,
    POST,
    QUARANTINE_PATH,
    RESERVED_PATHS,
    Message,
    ModuleRegistration,
    RecordEntry,
    RejectionError,
    Store,
)

PATH = "perception/language"


def _counter_clock() -> Callable[[], float]:
    ticks = itertools.count(1)
    return lambda: float(next(ticks))


def _perception_store(clock: Callable[[], float]) -> Store:
    store = Store(clock=clock)
    store.register_schema(PATH, [POST])
    store.register_module("perception", writes=[PATH], subscribes=["memory/working"])
    return store


def test_R1_R2_R4_R15_R40_R44_R46_tracer_module_write_reaches_record() -> None:
    store = _perception_store(_counter_clock())
    payload = {"content": {"text": "hi"}, "confidence": 0.5, "salience": 0.7}

    store.write("perception", PATH, POST, payload)

    record = store.record
    assert len(record) == 1
    entry = record[0]
    assert isinstance(entry, RecordEntry)
    assert entry.path == PATH
    message = entry.message
    assert isinstance(message, Message)
    field_names = [f.name for f in dataclasses.fields(Message)]
    assert field_names == ["source", "content", "confidence", "salience", "timestamp"]
    assert "ticks_unread" not in field_names
    assert not hasattr(message, "ticks_unread")
    assert message.source == "perception"
    assert message.timestamp == 1.0
    assert message.content == {"text": "hi"}
    assert message.confidence == 0.5
    assert message.salience == 0.7
    with pytest.raises(dataclasses.FrozenInstanceError):
        message.salience = 0.1  # type: ignore[misc]
    assert store.modules["perception"] == ModuleRegistration(
        writes=frozenset({PATH}), subscribes=frozenset({"memory/working"})
    )


def test_R24_boundaries_accepted() -> None:
    store = _perception_store(_counter_clock())

    store.write("perception", PATH, POST, {"content": "x", "confidence": 1.0, "salience": 0.0})

    message = store.record[0].message
    assert (message.confidence, message.salience) == (1.0, 0.0)


def test_R40_default_clock_is_system_time() -> None:
    store = Store()
    store.register_schema(PATH, [POST])
    store.register_module("perception", writes=[PATH], subscribes=[])

    before = time.time()
    store.write("perception", PATH, POST, {"content": "x", "confidence": 0.5, "salience": 0.5})
    after = time.time()

    assert before <= store.record[0].message.timestamp <= after


@pytest.mark.parametrize(
    ("method", "expected"),
    [
        ("write", ["self", "module", "path", "action", "payload"]),
        ("engine_write", ["self", "path", "action", "payload"]),
    ],
)
def test_R40_R44_write_signatures_take_no_source_or_timestamp(
    method: str, expected: list[str]
) -> None:
    parameters = inspect.signature(getattr(Store, method)).parameters

    assert list(parameters) == expected
    assert all(p.kind is not inspect.Parameter.VAR_KEYWORD for p in parameters.values())


def test_R16_R32_store_creates_no_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    store = _perception_store(_counter_clock())

    for i in range(3):
        store.write("perception", PATH, POST, {"content": i, "confidence": 0.5, "salience": 0.5})

    assert [e.message.content for e in store.record] == [0, 1, 2]
    assert list(tmp_path.iterdir()) == []


FORBIDDEN_IMPORTS = {
    "random", "uuid", "threading", "asyncio", "concurrent", "multiprocessing",
    "os", "pathlib", "io", "shutil", "tempfile", "sqlite3",
}  # fmt: skip


@pytest.mark.parametrize("filename", ["store.py", "__init__.py", "controller.py"])
def test_R29_R30_R31_R32_store_imports_stdlib_only_and_no_io(filename: str) -> None:
    assert workspace_package.__file__ is not None
    source = Path(workspace_package.__file__).with_name(filename).read_text(encoding="utf-8")
    tree = ast.parse(source)

    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module.split(".")[0])
        assert not isinstance(node, (ast.AsyncFunctionDef, ast.Await, ast.AsyncFor, ast.AsyncWith))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id != "open"

    imported.discard("positronic_mind")
    assert imported <= sys.stdlib_module_names
    assert imported.isdisjoint(FORBIDDEN_IMPORTS)


def _payload(content: object = "x", confidence: object = 0.5, salience: object = 0.5) -> object:
    return {"content": content, "confidence": confidence, "salience": salience}


def _paths_and_times(store: Store) -> list[tuple[str, float]]:
    return [(e.path, e.message.timestamp) for e in store.record]


def _rejection_store(clock: Callable[[], float]) -> Store:
    store = Store(clock=clock)
    store.register_schema(PATH, [POST])
    store.register_schema("cognition/plan", [POST])
    store.register_schema("multi/act", [POST, "amend"])
    store.register_schema("amend/only", ["amend"])
    writes = [PATH, "no/schema", "multi/act", "amend/only"]
    store.register_module("perception", writes=writes, subscribes=[])
    return store


VALID = {"content": "x", "confidence": 0.5, "salience": 0.5}
REJECTED_WRITES: list[tuple[str, str, str, str, object]] = [
    ("payload_has_source", "perception", PATH, POST, {**VALID, "source": "perception"}),
    ("payload_has_timestamp", "perception", PATH, POST, {**VALID, "timestamp": 9.0}),
    ("payload_extra_key", "perception", PATH, POST, {**VALID, "extra": 1}),
    ("payload_missing_salience", "perception", PATH, POST, {"content": "x", "confidence": 0.5}),
    ("payload_not_mapping", "perception", PATH, POST, ["x", 0.5, 0.5]),
    ("action_not_declared", "perception", PATH, "amend", VALID),
    ("action_declared_but_not_post", "perception", "multi/act", "amend", VALID),
    ("post_not_in_path_action_set", "perception", "amend/only", POST, VALID),
    ("no_schema_for_declared_path", "perception", "no/schema", POST, VALID),
    ("undeclared_path_with_schema", "perception", "cognition/plan", POST, VALID),
    ("unregistered_module", "stranger", PATH, POST, VALID),
    ("salience_1_4", "perception", PATH, POST, _payload(salience=1.4)),
    ("confidence_neg_0_1", "perception", PATH, POST, _payload(confidence=-0.1)),
    ("salience_nan", "perception", PATH, POST, _payload(salience=float("nan"))),
    ("salience_true", "perception", PATH, POST, _payload(salience=True)),
    ("confidence_false", "perception", PATH, POST, _payload(confidence=False)),
    ("salience_str", "perception", PATH, POST, _payload(salience="0.5")),
    ("salience_int_out_of_range", "perception", PATH, POST, _payload(salience=2)),
    ("content_object", "perception", PATH, POST, _payload(content=object())),
    ("content_set", "perception", PATH, POST, _payload(content={1, 2})),
    ("content_nan", "perception", PATH, POST, _payload(content=float("nan"))),
    ("content_inf", "perception", PATH, POST, _payload(content=float("inf"))),
    ("content_int_key", "perception", PATH, POST, _payload(content={1: "a"})),
    ("content_nested_int_key", "perception", PATH, POST, _payload(content={"a": [{2: "b"}]})),
    ("content_bool_key", "perception", PATH, POST, _payload(content={True: 1})),
]


@pytest.mark.parametrize(
    ("module", "path", "action", "payload"),
    [case[1:] for case in REJECTED_WRITES],
    ids=[case[0] for case in REJECTED_WRITES],
)
def test_R2_R3_R24_R37_R43_R47_R50_rejected_writes(
    module: str, path: str, action: str, payload: object
) -> None:
    store = _rejection_store(_counter_clock())
    store.write("perception", PATH, POST, VALID)
    before = store.record

    with pytest.raises(RejectionError):
        store.write(module, path, action, payload)  # type: ignore[arg-type]

    assert store.record == before
    store.write("perception", PATH, POST, VALID)
    assert store.record[-1].message.timestamp == 2.0


def test_R24_int_converted_to_float() -> None:
    store = _perception_store(_counter_clock())

    store.write("perception", PATH, POST, {"content": "x", "confidence": 0, "salience": 1})

    message = store.record[0].message
    assert (message.confidence, message.salience) == (0.0, 1.0)
    assert type(message.confidence) is float
    assert type(message.salience) is float


def test_R50_R51_content_is_strict_json_copy() -> None:
    store = _perception_store(_counter_clock())
    content: dict[str, object] = {"s": "a", "n": [1, 2.5, -3], "nested": {"k": ["v"]}}

    store.write("perception", PATH, POST, _payload(content=content))  # type: ignore[arg-type]
    store.write("perception", PATH, POST, _payload(content=(1, 2)))  # type: ignore[arg-type]
    content["s"] = "changed"
    content["added"] = True

    first, second = (e.message.content for e in store.record)
    assert first == {"s": "a", "n": [1, 2.5, -3], "nested": {"k": ["v"]}}
    assert second == [1, 2]
    assert type(second) is list


def _deep(kind: str, depth: int) -> object:
    value: object = [] if kind == "list" else {}
    for _ in range(depth):
        value = [value] if kind == "list" else {"k": value}
    return value


def _depth(value: object) -> int:
    depth = 0
    while isinstance(value, (list, dict)) and value:
        value = value[0] if isinstance(value, list) else value["k"]
        depth += 1
    return depth


@pytest.mark.parametrize("kind", ["list", "dict"])
def test_R43_R50_deep_content_recorded_or_rejected(kind: str) -> None:
    store = _perception_store(_counter_clock())
    content = _deep(kind, 5000)

    try:
        store.write("perception", PATH, POST, _payload(content=content))  # type: ignore[arg-type]
    except RejectionError:
        assert _paths_and_times(store) == []
        store.write("perception", PATH, POST, VALID)
        assert _paths_and_times(store) == [(PATH, 1.0)]
        return

    assert len(store.record) == 1
    recorded = store.record[0].message.content
    assert recorded is not content
    assert _depth(recorded) == 5000


def test_R51_record_content_immutable_to_readers() -> None:
    store = _perception_store(_counter_clock())
    store.write("perception", PATH, POST, _payload(content={"a": [1, 2]}))  # type: ignore[arg-type]

    content = store.record[0].message.content
    assert isinstance(content, dict)
    content["added"] = "x"
    content["a"].append(3)

    assert store.record[0].message.content == {"a": [1, 2]}


def test_R42_reregistration_replaces_declarations() -> None:
    store = Store(clock=_counter_clock())
    store.register_schema("a/b", [POST])
    store.register_schema("c/d", [POST])
    store.register_module("mod", writes=["a/b"], subscribes=["x/y"])

    store.register_module("mod", writes=["c/d"], subscribes=[])

    assert store.modules["mod"] == ModuleRegistration(frozenset({"c/d"}), frozenset())
    with pytest.raises(RejectionError):
        store.write("mod", "a/b", POST, VALID)
    assert _paths_and_times(store) == []
    store.write("mod", "c/d", POST, VALID)
    assert _paths_and_times(store) == [("c/d", 1.0)]


def test_R46_register_schema_then_write_accepted() -> None:
    store = Store(clock=_counter_clock())
    store.register_module("perception", writes=[PATH], subscribes=[])

    with pytest.raises(RejectionError):
        store.write("perception", PATH, POST, VALID)
    assert _paths_and_times(store) == []

    store.register_schema(PATH, [POST])
    store.write("perception", PATH, POST, VALID)

    assert _paths_and_times(store) == [(PATH, 1.0)]


def test_R38_R47_reserved_paths_preregistered_with_post() -> None:
    store = Store(clock=_counter_clock())

    assert RESERVED_PATHS == frozenset({ERROR_PATH, QUARANTINE_PATH})
    assert store.schemas[ERROR_PATH] == frozenset({POST})
    assert store.schemas[QUARANTINE_PATH] == frozenset({POST})


def test_R39_R44_R49_engine_write_recorded_with_engine_source() -> None:
    store = Store(clock=_counter_clock())

    store.engine_write(ERROR_PATH, POST, {**VALID, "content": {"module": "perception"}})
    store.engine_write(QUARANTINE_PATH, POST, VALID)

    assert ENGINE_SOURCE == "engine"
    assert [(e.path, e.message.source, e.message.timestamp) for e in store.record] == [
        (ERROR_PATH, ENGINE_SOURCE, 1.0),
        (QUARANTINE_PATH, ENGINE_SOURCE, 2.0),
    ]
    assert store.record[0].message.content == {"module": "perception"}


def test_R15_R22_R41_reserved_writes_recorded_not_candidates() -> None:
    store = _perception_store(_counter_clock())

    store.write("perception", PATH, POST, VALID)
    store.engine_write(ERROR_PATH, POST, VALID)
    store.engine_write(QUARANTINE_PATH, POST, VALID)

    assert _paths_and_times(store) == [(PATH, 1.0), (ERROR_PATH, 2.0), (QUARANTINE_PATH, 3.0)]
    first, second = store.candidates, store.candidates
    assert isinstance(first, tuple)
    assert first == second == (store.record[0],)
    removers = ("remove", "pop", "discard", "clear", "delete")
    public = [name for name in dir(Store) if not name.startswith("_")]
    assert [name for name in public if any(word in name for word in removers)] == []


def test_R41_R51_candidate_content_immutable_to_readers() -> None:
    store = _perception_store(_counter_clock())
    store.write("perception", PATH, POST, {**VALID, "content": {"a": [1, 2]}})

    content = store.candidates[0].message.content
    assert isinstance(content, dict)
    content["added"] = "x"
    content["a"].append(3)

    assert store.candidates[0].message.content == {"a": [1, 2]}
    assert store.record[0].message.content == {"a": [1, 2]}


REJECTED_ENGINE_AND_REGISTRATION: list[tuple[str, Callable[[Store], None]]] = [
    ("module_declared_reserved_path", lambda s: s.write("rogue", ERROR_PATH, POST, VALID)),
    ("engine_non_reserved_path", lambda s: s.engine_write(PATH, POST, VALID)),
    ("engine_bad_action", lambda s: s.engine_write(ERROR_PATH, "amend", VALID)),
    (
        "engine_content_not_strict_json",
        lambda s: s.engine_write(ERROR_PATH, POST, {**VALID, "content": {1: "a"}}),
    ),
    ("register_schema_error_path", lambda s: s.register_schema(ERROR_PATH, [POST])),
    ("register_schema_quarantine_path", lambda s: s.register_schema(QUARANTINE_PATH, [POST])),
    ("register_schema_twice", lambda s: s.register_schema(PATH, [POST, "amend"])),
    (
        "register_module_engine_name",
        lambda s: s.register_module(ENGINE_SOURCE, writes=[PATH], subscribes=[]),
    ),
]


@pytest.mark.parametrize(
    "attempt",
    [case[1] for case in REJECTED_ENGINE_AND_REGISTRATION],
    ids=[case[0] for case in REJECTED_ENGINE_AND_REGISTRATION],
)
def test_R38_R39_R43_R46_R48_R49_engine_and_registration_rejections(
    attempt: Callable[[Store], None],
) -> None:
    store = _perception_store(_counter_clock())
    store.register_module("rogue", writes=[ERROR_PATH], subscribes=[])
    store.write("perception", PATH, POST, VALID)
    store.engine_write(ERROR_PATH, POST, VALID)
    record, schemas, modules = store.record, dict(store.schemas), dict(store.modules)

    with pytest.raises(RejectionError):
        attempt(store)

    assert (store.record, dict(store.schemas), dict(store.modules)) == (record, schemas, modules)
    store.write("perception", PATH, POST, VALID)
    assert store.record[-1].message.timestamp == 3.0


def _replay(store: Store) -> None:
    store.write("perception", PATH, POST, VALID)
    store.engine_write(ERROR_PATH, POST, {**VALID, "content": {"module": "perception"}})
    with pytest.raises(RejectionError):
        store.write("perception", PATH, POST, {**VALID, "salience": 2})
    store.write("perception", PATH, POST, {**VALID, "content": [1, {"b": 2}], "confidence": 1})


def test_R30_R40_replay_with_separate_clocks_is_identical() -> None:
    first, second = _perception_store(_counter_clock()), _perception_store(_counter_clock())

    _replay(first)
    _replay(second)

    assert len(first.record) == 3
    assert first.record == second.record
    assert first.candidates == second.candidates
