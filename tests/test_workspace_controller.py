import inspect
import itertools
import math
from collections.abc import Callable, Iterable, Iterator

import pytest

from positronic_mind.workspace import (
    ENGINE_SOURCE,
    ERROR_PATH,
    POST,
    QUARANTINE_PATH,
    Clock,
    Controller,
    Message,
    Module,
    ModuleRegistration,
    ModuleState,
    RecordEntry,
    RejectionError,
    Store,
    Write,
)

TASK = "in/task"
RESULT = "out/result"


def _payload(salience: float, content: object = "x") -> dict[str, object]:
    return {"content": content, "confidence": 0.5, "salience": salience}


def test_R5_R6_R22_R52_R53_R54_tracer_tick_delivers_executes_and_applies() -> None:
    # Resolved here so the file collects before the controller exists (T1 must fail as a test).
    from positronic_mind.workspace import Controller, Write

    store = Store(clock=itertools.count(1.0).__next__)
    store.register_schema(TASK, [POST])
    store.register_schema(RESULT, [POST])
    controller = Controller(store)
    calls: list[object] = []

    def worker(inbox: tuple[RecordEntry, ...]) -> Iterable[Write]:
        calls.append(inbox)
        return [(RESULT, POST, _payload(1.0, "a")), (RESULT, POST, _payload(0.2, "b"))]

    controller.register("feeder", lambda inbox: [], writes=[TASK], subscribes=[])
    controller.register("worker", worker, writes=[RESULT], subscribes=[TASK])
    controller.register("watcher", lambda inbox: [], writes=[], subscribes=[])
    store.engine_write(ERROR_PATH, POST, {"content": {}, "confidence": 1.0, "salience": 0.0})
    store.write("feeder", TASK, POST, _payload(0.5))
    task = RecordEntry(TASK, Message("feeder", "x", 0.5, 0.5, 2.0))

    controller.tick()

    assert [type(c) for c in calls] == [tuple]
    assert calls[0] == (task,)
    assert controller.state("feeder").inbox == (task,)
    assert controller.state("watcher").inbox == (task,)
    assert controller.state("worker").inbox == ()
    assert [(e.path, e.message.source, e.message.salience) for e in store.record] == [
        (ERROR_PATH, ENGINE_SOURCE, 0.0),
        (TASK, "feeder", 0.5),
        (RESULT, "worker", 1.0),
        (RESULT, "worker", 0.2),
    ]
    assert store.modules["worker"] == ModuleRegistration(
        writes=frozenset({RESULT}), subscribes=frozenset({TASK})
    )

    controller.tick()

    high = RecordEntry(RESULT, Message("worker", "a", 0.5, 1.0, 3.0))
    for name in ("feeder", "worker", "watcher"):
        assert controller.state(name).inbox[-1] == high
        assert all(e.path != ERROR_PATH for e in controller.state(name).inbox)
    assert controller.state("watcher").inbox == (task, high)
    assert len(calls) == 1


def _store(times: list[float] | None = None) -> Store:
    clock = iter(times).__next__ if times else itertools.count(1.0).__next__
    store = Store(clock=clock)
    store.register_schema(TASK, [POST])
    store.register_schema(RESULT, [POST])
    return store


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_modules_per_tick": 0},
        {"age_weight": -0.1},
        {"age_weight": math.nan},
        {"age_weight": math.inf},
        {"quarantine_after": -1},
        {"max_inbox": -1},
    ],
    ids=[
        "cap_zero",
        "age_weight_negative",
        "age_weight_nan",
        "age_weight_inf",
        "quarantine_after_negative",
        "max_inbox_negative",
    ],
)
def test_R10_R11_R20_R36_constructor_defaults_and_rejections(kwargs: dict[str, float]) -> None:
    parameters = inspect.signature(Controller).parameters
    defaults = {name: p.default for name, p in parameters.items() if name != "store"}
    assert defaults == {
        "max_modules_per_tick": 3,
        "age_weight": 0.1,
        "quarantine_after": 3,
        "max_inbox": 64,
    }
    Controller(_store(), max_modules_per_tick=1, age_weight=0.0, quarantine_after=0, max_inbox=0)

    with pytest.raises(RejectionError):
        Controller(_store(), **kwargs)  # type: ignore[arg-type]


HIGH_WRITE = [(RESULT, POST, _payload(1.0, "r"))]

COMPETITION = [
    # id, clock times, feeds (content, salience), writes of "a", ticks, delivered, executed
    ("highest_raw_wins", None, [("p", 0.4), ("q", 0.9), ("r", 0.2)], [], 1, ["q"], ["a"]),
    (
        "equal_salience_equal_time_record_order",
        [1.0] * 2,
        [("p", 0.5), ("q", 0.5)],
        [],
        1,
        ["p"],
        ["a"],
    ),
    ("equal_salience_earlier_time_wins", [2.0, 1.0], [("p", 0.5), ("q", 0.5)], [], 1, ["q"], ["a"]),
    ("winner_not_candidate_again", None, [("p", 0.9), ("q", 0.5)], [], 2, ["p", "q"], ["a", "b"]),
    ("no_candidate_still_executes", None, [("p", 0.5)], [], 2, ["p"], ["a", "b"]),
    ("write_during_tick_competes_next", None, [("p", 0.5)], HIGH_WRITE, 2, ["p", "r"], ["a", "b"]),
]


@pytest.mark.parametrize(
    ("times", "feeds", "a_writes", "ticks", "delivered", "executed"),
    [case[1:] for case in COMPETITION],
    ids=[case[0] for case in COMPETITION],
)
def test_R5_R23_R25_R26_R54_competition(
    times: list[float] | None,
    feeds: list[tuple[str, float]],
    a_writes: list[Write],
    ticks: int,
    delivered: list[str],
    executed: list[str],
) -> None:
    store = _store(times)
    controller = Controller(store, max_modules_per_tick=1)
    calls: list[str] = []

    def logged(name: str, writes: list[Write]) -> Module:
        return lambda inbox: calls.append(name) or writes  # type: ignore[func-returns-value]

    controller.register("feeder", lambda inbox: [], writes=[TASK], subscribes=[])
    controller.register("a", logged("a", a_writes), writes=[RESULT], subscribes=[TASK])
    controller.register("b", logged("b", []), writes=[], subscribes=[TASK])
    for content, salience in feeds:
        store.write("feeder", TASK, POST, _payload(salience, content))

    for _ in range(ticks):
        controller.tick()

    assert [e.message.content for e in controller.state("feeder").inbox] == delivered
    assert calls == executed
    assert [e.message.content for e in store.record if e.path == TASK] == [c for c, _ in feeds]


def test_R55_each_inbox_gets_its_own_copy() -> None:
    store = _store()
    controller = Controller(store)
    received: list[object] = []

    def mutator(inbox: tuple[RecordEntry, ...]) -> Iterable[Write]:
        content = inbox[0].message.content
        assert isinstance(content, dict)
        content["k"] = "mutated"
        return []

    def reader(inbox: tuple[RecordEntry, ...]) -> Iterable[Write]:
        received.append(inbox[0].message.content)
        return []

    controller.register("feeder", lambda inbox: [], writes=[TASK], subscribes=[])
    controller.register("mutator", mutator, writes=[], subscribes=[TASK])
    controller.register("reader", reader, writes=[], subscribes=[TASK])
    store.write("feeder", TASK, POST, _payload(0.5, {"k": "v"}))

    controller.tick()

    assert received == [{"k": "v"}]
    assert controller.state("feeder").inbox[0].message.content == {"k": "v"}


@pytest.mark.parametrize("direction", ["snapshot_to_inbox", "inbox_to_snapshot"])
def test_R55_H2_snapshot_content_is_not_shared_with_inbox(direction: str) -> None:
    store = _store()
    controller = Controller(store, max_modules_per_tick=1)
    received: list[object] = []

    def waiter(inbox: tuple[RecordEntry, ...]) -> Iterable[Write]:
        content = inbox[0].message.content
        assert isinstance(content, dict)
        received.append(dict(content))
        content["k"] = "changed by module"
        return []

    controller.register("feeder", lambda inbox: [], writes=[TASK], subscribes=[])
    controller.register("first", lambda inbox: [], writes=[], subscribes=[TASK])
    controller.register("waiter", waiter, writes=[], subscribes=[TASK])
    store.write("feeder", TASK, POST, _payload(0.5, {"k": "v"}))
    controller.tick()
    snapshot = controller.state("waiter")
    content = snapshot.inbox[0].message.content
    assert received == [] and isinstance(content, dict)
    if direction == "snapshot_to_inbox":
        content["k"] = "changed in snapshot"

    controller.tick()

    assert received == [{"k": "v"}]
    if direction == "inbox_to_snapshot":
        assert snapshot.inbox[0].message.content == {"k": "v"}


def _depth(content: object) -> int:
    depth = 0
    while isinstance(content, list):
        content, depth = (content[0] if content else None), depth + 1
    return depth


def test_R55_R6_deeply_nested_winner_delivered_to_every_inbox() -> None:
    # 700: copy.deepcopy recurses past the limit here, while the store's JSON accepts it on 3.11.
    nested: list[object] = []
    for _ in range(699):
        nested = [nested]
    store = _store()
    controller = Controller(store)
    controller.register("feeder", lambda inbox: [], writes=[TASK], subscribes=[])
    controller.register("watcher", lambda inbox: [], writes=[], subscribes=[])
    store.write("feeder", TASK, POST, _payload(0.5, nested))
    assert [_depth(e.message.content) for e in store.candidates] == [700]

    controller.tick()

    for name in ("feeder", "watcher"):
        assert [_depth(e.message.content) for e in controller.state(name).inbox] == [700]


Feeds = Callable[[int], list[tuple[str, float]]]
Hook = Callable[[int, Controller, Callable[[str], Module]], None]
Run = tuple[
    list[list[str]], list[dict[str, ModuleState]], dict[str, list[tuple[RecordEntry, ...]]], Store
]
X, A, B, C, HOT, QUIET = "in/x", "in/a", "in/b", "in/c", "in/hot", "in/quiet"


def _script(feeds: dict[int, list[tuple[str, float]]]) -> Feeds:
    return lambda t: feeds.get(t, [])


def _drive(
    subs: dict[str, list[str]],
    feeds: Feeds,
    ticks: int,
    clock: Clock,
    hook: Hook | None = None,
    **kw: float,
) -> Run:
    """Feeder first, then `subs` in order; `hook` then `feeds(t)` run before tick t."""
    store = Store(clock=clock)
    paths = [X, A, B, C, HOT, QUIET]
    for path in paths:
        store.register_schema(path, [POST])
    controller = Controller(store, **kw)  # type: ignore[arg-type]
    calls: list[str] = []
    received: dict[str, list[tuple[RecordEntry, ...]]] = {name: [] for name in subs}

    def recorder(name: str) -> Module:
        return lambda inbox: calls.append(name) or received.setdefault(name, []).append(inbox) or []  # type: ignore[func-returns-value]

    controller.register("feeder", lambda inbox: [], writes=paths, subscribes=[])
    for name, subscribes in subs.items():
        controller.register(name, recorder(name), writes=[], subscribes=subscribes)
    executed: list[list[str]] = []
    states: list[dict[str, ModuleState]] = []
    for t in range(1, ticks + 1):
        if hook is not None:
            hook(t, controller, recorder)
        for path, salience in feeds(t):
            store.write("feeder", path, POST, _payload(salience, f"{path}@{t}"))
        start = len(calls)
        controller.tick()
        executed.append(calls[start:])
        states.append({name: controller.state(name) for name in subs})
    return executed, states, received, store


ONE = {"max_modules_per_tick": 1}
EXACT = {"max_modules_per_tick": 1, "age_weight": 0.25}
X5 = {f"x{i}": [X] for i in range(1, 6)}
EXACT_FEEDS = _script({1: [(X, 1.0)], 2: [(A, 0.5)], 3: [(A, 0.25)], 4: [(B, 0.1)], 6: [(B, 1.0)]})
EXACT_RUN = [[f"x{i}"] for i in range(1, 6)]
SELECTION = [
    # id, kwargs, subs in registration order, feeds, executed per tick. Clock is constant (1.0).
    (
        "default_cap_three_of_eight",
        {},
        {f"m{i}": [A] for i in range(8)},
        _script({1: [(A, 0.5)]}),
        [["m0", "m1", "m2"]],
    ),
    # Tick 4 has no candidate; aged keys b 0.7+0.1*1, a 0.3+0.1*2, c 0.0+0.1*3.
    (
        "aged_rank_cap_two",
        {"max_modules_per_tick": 2},
        {"x1": [A, B, C], "x2": [A, B, C], "a": [A], "b": [B], "c": [C]},
        _script({1: [(C, 0.0)], 2: [(A, 0.3)], 3: [(B, 0.7)]}),
        [["x1", "x2"]] * 3 + [["b", "a"]],
    ),
    (
        "unsubscribed_only_not_selected",
        {},
        {"u": [B], "w": [A]},
        _script({1: [(A, 0.5)]}),
        [["w"], []],
    ),
    # Tick 6: a 1.0 candidate wins; m holds 0.5 and 0.25 with ticks_unread 4 (0.5 + 0.25 * 4)
    # and n holds 1.0 with ticks_unread 2 (1.0 + 0.25 * 2). Exactly equal: registration decides.
    ("aged_key_exact", EXACT, X5 | {"m": [A], "n": [B]}, EXACT_FEEDS, EXACT_RUN + [["m"]]),
    ("aged_key_exact_reversed", EXACT, X5 | {"n": [B], "m": [A]}, EXACT_FEEDS, EXACT_RUN + [["n"]]),
    (
        "age_weight_zero_unaged",
        ONE | {"age_weight": 0.0},
        {"h": [HOT, QUIET], "low": [QUIET]},
        lambda t: [(QUIET, 0.1) if t == 1 else (HOT, 0.5)],
        [["h"]] * 40,
    ),
    ("tie_registration_order", ONE, {"b": [A], "a": [A]}, _script({1: [(A, 0.5)]}), [["b"]]),
]


@pytest.mark.parametrize(
    ("kwargs", "subs", "feeds", "executed"),
    [case[1:] for case in SELECTION],
    ids=[case[0] for case in SELECTION],
)
def test_R7_R8_R9_R12_R23_R33_selection(
    kwargs: dict[str, float], subs: dict[str, list[str]], feeds: Feeds, executed: list[list[str]]
) -> None:
    assert _drive(subs, feeds, len(executed), lambda: 1.0, **kwargs)[0] == executed


def test_R23_best_message_tie_uses_earliest_timestamp() -> None:
    # A@1, B@2, A@3 (all 0.5) reach n and m while they subscribe to nothing; before tick 4 both
    # re-subscribe, n (registered first) to B and m to A. m's best is A@1, earlier than B@2.
    def hook(t: int, controller: Controller, recorder: Callable[[str], Module]) -> None:
        if t == 4:
            controller.register("n", recorder("n"), writes=[], subscribes=[B])
            controller.register("m", recorder("m"), writes=[], subscribes=[A])

    feeds = _script({1: [(A, 0.5)], 2: [(B, 0.5)], 3: [(A, 0.5)]})
    run = _drive({"n": [], "m": []}, feeds, 4, itertools.count(1.0).__next__, hook, **ONE)
    assert run[0] == [[], [], [], ["m"]]


AGING = [
    # id, subs, feeds, executed per tick, ticks_unread per tick, inbox paths of each call. Cap 1.
    (
        "executed_drained_and_reset",
        {"x": [A, B], "w": [A]},
        _script({1: [(A, 0.5)], 2: [(B, 0.9)]}),
        [["x"], ["x"], ["w"]],
        {"x": [0, 0, 0], "w": [1, 2, 0]},
        {"w": [[A, B]]},
    ),
    (
        "waiting_module_gains_one",
        {"a": [HOT, A], "b": [A]},
        _script({1: [(A, 0.1)], 2: [(HOT, 1.0)]}),
        [["a"], ["a"]],
        {"a": [0, 0], "b": [1, 2]},
        {},
    ),
    (
        "no_candidate_unselected_age",
        {"a": [A], "b": [A], "c": [A]},
        _script({1: [(A, 0.5)]}),
        [["a"], ["b"]],
        {"a": [0, 0], "b": [1, 0], "c": [1, 2]},
        {},
    ),
]


@pytest.mark.parametrize(
    ("subs", "feeds", "executed", "unread", "received"),
    [case[1:] for case in AGING],
    ids=[case[0] for case in AGING],
)
def test_R14_R26_R52_aging_and_drain(
    subs: dict[str, list[str]],
    feeds: Feeds,
    executed: list[list[str]],
    unread: dict[str, list[int]],
    received: dict[str, list[list[str]]],
) -> None:
    clock = itertools.count(1.0).__next__
    ran, states, calls, _ = _drive(subs, feeds, len(executed), clock, max_modules_per_tick=1)

    assert ran == executed
    assert {name: [s[name].ticks_unread for s in states] for name in subs} == unread
    for names, state in zip(ran, states, strict=True):
        assert all(state[name].inbox == () for name in names)
    for name, paths in received.items():
        assert [type(call) for call in calls[name]] == [tuple] * len(paths)
        assert [[e.path for e in call] for call in calls[name]] == paths


def _hot(quiet: dict[int, tuple[str, float]]) -> Feeds:
    return lambda t: [quiet[t]] if t in quiet else [(HOT, 1.0)]


def _rereg(at: int, name: str, tag: str, subscribes: list[str], unread: int | None = None) -> Hook:
    """Before tick `at`, re-register `name` with a callable logging as `tag`.

    With `unread`, assert `name`'s ticks_unread right after registering, before the tick (R21).
    """

    def hook(t: int, controller: Controller, recorder: Callable[[str], Module]) -> None:
        if t == at:
            controller.register(name, recorder(tag), writes=[], subscribes=subscribes)
            if unread is not None:
                assert controller.state(name).ticks_unread == unread

    return hook


def _quarantine_then_rereg(
    t: int, controller: Controller, recorder: Callable[[str], Module]
) -> None:
    def failing(inbox: tuple[RecordEntry, ...]) -> Iterable[Write]:
        recorder("m")(inbox)
        raise ValueError("boom")

    if t in (1, 20):
        assert controller.state("m").quarantined == (t == 20)
        module = failing if t == 1 else recorder("m")
        controller.register("m", module, writes=[], subscribes=[QUIET])


def _alternating(t: int) -> list[tuple[str, float]]:
    return [] if t > 11 else [(QUIET, 0.1)] if t % 2 else [(HOT, 1.0)]


Q2 = {2: (QUIET, 0.1)}
STARVATION = [
    # id, kwargs, competitors (count, subscribes), feeds, hook, (tick, t - O) of each run of m.
    ("cap1_two_hot_competitors", ONE, (2, [HOT]), _hot(Q2), None, [(12, 10)]),
    ("default_cap_eight_competitors", {}, (8, [HOT]), _hot(Q2), None, [(12, 10)]),
    ("higher_message_while_waiting", ONE, (2, [HOT]), _hot(Q2 | {6: (QUIET, 0.5)}), None, [(7, 5)]),
    # Each HOT winner evicts m's only QUIET message (R35), so its wait restarts until tick 11.
    (
        "max_inbox_one_alternating",
        ONE | {"max_inbox": 1},
        (2, [HOT, QUIET]),
        _alternating,
        None,
        [(13, 2)],
    ),
    # Re-subscribing m to A matches nothing in its inbox (R21): no unread input until tick 7.
    (
        "reregister_nonmatching_then_input",
        ONE,
        (2, [HOT]),
        _hot(Q2 | {7: (A, 0.1)}),
        _rereg(5, "m", "m", [A]),
        [(17, 10)],
    ),
    # M fails at tick 12 and is quarantined; QUIET@14 arrives; re-registered before tick 20 (O = 19).
    (
        "quarantined_gains_input_then_reregistered",
        ONE | {"quarantine_after": 1},
        (2, [HOT]),
        _hot(Q2 | {14: (QUIET, 0.1)}),
        _quarantine_then_rereg,
        [(12, 10), (24, 5)],
    ),
]


@pytest.mark.parametrize(
    ("kwargs", "competitors", "feeds", "hook", "waits"),
    [case[1:] for case in STARVATION],
    ids=[case[0] for case in STARVATION],
)
def test_R13_starvation_bound(
    kwargs: dict[str, float],
    competitors: tuple[int, list[str]],
    feeds: Feeds,
    hook: Hook | None,
    waits: list[tuple[int, int]],
) -> None:
    count, paths = competitors
    subs = {f"c{i}": paths for i in range(count)} | {"m": [QUIET]}
    ran, states, *_ = _drive(subs, feeds, 30, itertools.count(1.0).__next__, hook, **kwargs)
    n = len(subs) + 1  # the feeder is registered with the controller too
    bound = math.ceil(1 / 0.1) + math.ceil((n - 1) / kwargs.get("max_modules_per_tick", 3))
    origin: int | None = None  # spec.md "R13 counting convention"
    seen: list[tuple[int, int]] = []
    quarantined = False

    for t, (names, state) in enumerate(zip(ran, states, strict=True), start=1):
        if quarantined and not state["m"].quarantined:
            origin = t - 1  # re-registered out of quarantine between tick t - 1 and tick t
        quarantined = state["m"].quarantined
        if "m" in names:
            assert origin is not None and t - origin <= bound
            seen.append((t, t - origin))
            origin = None
        elif state["m"].ticks_unread == 0 or quarantined:
            origin = None
        elif origin is None:
            origin = t
        assert origin is None or t - origin < bound, f"m starved past the bound at tick {t}"

    assert seen == waits


UNAGED = {"max_modules_per_tick": 1, "age_weight": 0.0}
INBOX = [
    # id, max_inbox, subs (m never runs), feeds, m's ticks_unread per tick, m's final inbox.
    ("drops_oldest_unsubscribed_first", 2, {"x": [A, B], "m": [A]},
     _script({1: [(A, 0.5)], 2: [(B, 0.5)], 3: [(B, 0.5)]}), [1, 2, 3], ["in/a@1", "in/b@3"]),
    ("drops_older_of_two_unsubscribed", 3, {"x": [A, B, C], "m": [A]},
     _script({1: [(B, 0.5)], 2: [(C, 0.5)], 3: [(A, 0.5)], 4: [(A, 0.5)]}), [0, 0, 1, 2],
     ["in/c@2", "in/a@3", "in/a@4"]),
    ("drops_oldest_subscribed_when_all_subscribed", 2, {"x": [A], "m": [A]},
     lambda t: [(A, 0.5)], [1, 2, 3], ["in/a@2", "in/a@3"]),
    ("only_subscribed_dropped_resets_age", 1, {f"x{i}": [A, B] for i in range(3)} | {"m": [A]},
     _script({1: [(A, 0.5)], 4: [(B, 0.5)]}), [1, 2, 3, 0], ["in/b@4"]),
    ("zero_is_unbounded_200", 0, {"x": [A], "m": []},
     lambda t: [(A, 0.5)], [0] * 200, [f"in/a@{t}" for t in range(1, 201)]),
]  # fmt: skip


@pytest.mark.parametrize(
    ("max_inbox", "subs", "feeds", "unread", "inbox"),
    [case[1:] for case in INBOX],
    ids=[case[0] for case in INBOX],
)
def test_R14_R33_R35_R36_inbox_bound(
    max_inbox: int, subs: dict[str, list[str]], feeds: Feeds, unread: list[int], inbox: list[str]
) -> None:
    ran, states, _, store = _drive(
        subs, feeds, len(unread), lambda: 1.0, max_inbox=max_inbox, **UNAGED
    )

    assert all("m" not in names for names in ran)
    assert [s["m"].ticks_unread for s in states] == unread
    assert [e.message.content for e in states[-1]["m"].inbox] == inbox
    fed = [f"{path}@{t}" for t in range(1, len(unread) + 1) for path, _ in feeds(t)]
    assert [e.message.content for e in store.record] == fed


def _engine(t: int, controller: Controller, recorder: Callable[[str], Module]) -> None:
    with pytest.raises(RejectionError):
        controller.register("engine", recorder("engine"), writes=[], subscribes=[A])
    with pytest.raises(KeyError):
        controller.state("engine")


AB = _script({1: [(A, 0.5)], 2: [(B, 0.5)]})
REREGISTRATION = [
    # id, hook, feeds, executed per tick, a's ticks_unread per tick, a's final inbox paths.
    # Tick 3: a (re-subscribed to B, registered before b) ties b on B@2 and its new callable runs.
    ("keeps_inbox_and_position_replaces_callable", _rereg(3, "a", "a2", [B]), AB,
     [["x"], ["x"], ["a2"]], [1, 2, 0], []),
    ("ticks_unread_kept_when_input_remains", _rereg(3, "a", "a2", [A, C], unread=2),
     _script({1: [(A, 0.5)], 2: [(B, 0.5)], 3: [(B, 0.5)]}), [["x"]] * 3, [1, 2, 3], [A, B, B]),
    ("ticks_unread_zero_when_no_input_remains", _rereg(3, "a", "a2", [C], unread=0),
     _script({1: [(A, 0.5)], 2: [(B, 0.5)], 3: [(B, 0.5)]}), [["x"]] * 3, [1, 2, 0], [A, B, B]),
    ("engine_name_rejected", _engine, AB, [["x"], ["x"]], [1, 2], [A, B]),
]  # fmt: skip


@pytest.mark.parametrize(
    ("hook", "feeds", "executed", "unread", "inbox"),
    [case[1:] for case in REREGISTRATION],
    ids=[case[0] for case in REREGISTRATION],
)
def test_R21_R23_R52_reregistration(
    hook: Hook, feeds: Feeds, executed: list[list[str]], unread: list[int], inbox: list[str]
) -> None:
    subs = {"x": [A, B], "a": [A], "b": [B]}
    ran, states, calls, _ = _drive(subs, feeds, len(executed), lambda: 1.0, hook, **UNAGED)

    assert ran == executed
    assert [s["a"].ticks_unread for s in states] == unread
    assert [e.path for e in states[-1]["a"].inbox] == inbox
    assert [[e.path for e in call] for call in calls.get("a2", [])] == (
        [[A, B]] if ["a2"] in executed else []
    )


class _Unprintable(Exception):
    def __str__(self) -> str:
        raise RuntimeError("no text")


def _raises(exc: Exception) -> Module:
    def module(inbox: tuple[RecordEntry, ...]) -> Iterable[Write]:
        raise exc

    return module


def _one_then_raise(inbox: tuple[RecordEntry, ...]) -> Iterator[Write]:
    yield (RESULT, POST, _payload(0.5, "first"))
    raise RuntimeError("late")


def _list_path_error() -> tuple[str, str]:
    """The store's own text for a list path, which differs across Python versions."""
    with pytest.raises(TypeError) as raised:
        _store().write("b", ["x"], POST, {})  # type: ignore[arg-type]
    return "TypeError", str(raised.value)


FIRST: Write = (RESULT, POST, _payload(0.5, "first"))
LIST_PATH = _list_path_error()
FAILURES = [
    # id, the middle module, (error, message) on workspace/error, RESULT contents applied.
    ("raises_value_error", _raises(ValueError("bad")), ("ValueError", "bad"), []),
    ("returns_none", lambda inbox: None, ("TypeError", "'NoneType' object is not iterable"), []),
    ("returns_two_tuple", lambda inbox: [FIRST, (RESULT, POST)],
     ("ValueError", "not enough values to unpack (expected 3, got 2)"), []),
    ("generator_raises_after_one", _one_then_raise, ("RuntimeError", "late"), []),
    ("undeclared_path_mid_sequence", lambda inbox: [FIRST, (TASK, POST, _payload(0.5)), FIRST],
     ("RejectionError", "undeclared path 'in/task' for module 'b'"), ["first"]),
    ("store_write_type_error", lambda inbox: [FIRST, (["x"], POST, _payload(0.5))], LIST_PATH,
     ["first"]),
    ("unprintable_exception", _raises(_Unprintable()), ("_Unprintable", "<unprintable>"), []),
]  # fmt: skip


@pytest.mark.parametrize(
    ("failing", "error", "applied"), [c[1:] for c in FAILURES], ids=[c[0] for c in FAILURES]
)
def test_R17_R53_module_failures(
    failing: Module, error: tuple[str, str], applied: list[str]
) -> None:
    store = _store()
    controller = Controller(store)
    calls: list[str] = []

    def logged(name: str, module: Module) -> Module:
        return lambda inbox: calls.append(name) or module(inbox)  # type: ignore[func-returns-value]

    controller.register("feeder", lambda inbox: [], writes=[TASK], subscribes=[])
    for name, module in (("a", lambda inbox: []), ("b", failing), ("c", lambda inbox: [])):
        controller.register(name, logged(name, module), writes=[RESULT], subscribes=[TASK])
    store.write("feeder", TASK, POST, _payload(0.5))

    controller.tick()

    assert calls == ["a", "b", "c"]
    content = {"module": "b", "error": error[0], "message": error[1]}
    assert [
        (e.message.source, e.message.content, e.message.confidence, e.message.salience)
        for e in store.record
        if e.path == ERROR_PATH
    ] == [(ENGINE_SOURCE, content, 1.0, 0.0)]
    assert [e.message.content for e in store.record if e.path == RESULT] == applied
    assert [controller.state(n).consecutive_failures for n in "abc"] == [0, 1, 0]
    controller.tick()
    names = ("feeder", "a", "b", "c")
    assert all(e.path != ERROR_PATH for n in names for e in controller.state(n).inbox)


QUARANTINE = [
    # id, quarantine_after, outcome of each call of q ("f" raises), re-register before tick,
    # q ran per tick, q's final (consecutive_failures, quarantined). X is fed every tick.
    ("consecutive_not_cumulative", 3, "ffsfff", 0, "1" * 6 + "0" * 14, (3, True)),
    ("quarantine_record", 3, "fff", 0, "111", (3, True)),
    ("quarantined_still_receives_delivery", 1, "f", 0, "100", (1, True)),
    ("zero_disables", 0, "f" * 10, 0, "1" * 10, (10, False)),
    ("reregister_clears_quarantine", 1, "f", 21, "1" + "0" * 19 + "1" * 5, (0, False)),
]


@pytest.mark.parametrize(
    ("after", "outcomes", "rereg", "ran", "final"),
    [c[1:] for c in QUARANTINE],
    ids=[c[0] for c in QUARANTINE],
)
def test_R6_R18_R19_R20_R21_R33_quarantine(
    after: int, outcomes: str, rereg: int, ran: str, final: tuple[int, bool]
) -> None:
    store = Store(clock=itertools.count(1.0).__next__)
    store.register_schema(X, [POST])
    controller = Controller(store, quarantine_after=after)
    calls: list[int] = []
    t = 0

    def q(inbox: tuple[RecordEntry, ...]) -> Iterable[Write]:
        calls.append(t)
        if outcomes[len(calls) - 1 : len(calls)] == "f":
            raise ValueError("boom")
        return []

    controller.register("feeder", lambda inbox: [], writes=[X], subscribes=[])
    controller.register("q", q, writes=[], subscribes=[X])
    controller.register("w", lambda inbox: [], writes=[], subscribes=[])
    for t in range(1, len(ran) + 1):
        if t == rereg:
            assert controller.state("q").quarantined
            controller.register("q", q, writes=[], subscribes=[X])
            assert controller.state("q").consecutive_failures == 0
        store.write("feeder", X, POST, _payload(0.5, f"{X}@{t}"))
        controller.tick()

    state, record = controller.state("q"), store.record
    assert "".join("1" if tick in calls else "0" for tick in range(1, len(ran) + 1)) == ran
    assert (state.consecutive_failures, state.quarantined) == final
    errors = [(ERROR_PATH, {"module": "q", "error": "ValueError", "message": "boom"})]
    quarantine = [(QUARANTINE_PATH, {"module": "q", "consecutive_failures": after})]
    engine = [e for e in record if e.message.source == ENGINE_SOURCE]
    expected = errors * outcomes.count("f") + (quarantine if after else [])
    assert [(e.path, e.message.content) for e in engine] == expected
    assert {(e.message.confidence, e.message.salience) for e in engine} <= {(1.0, 0.0)}
    assert all(
        record[i - 1].path == ERROR_PATH for i, e in enumerate(record) if e.path == QUARANTINE_PATH
    )
    fed = [f"{X}@{tick}" for tick in range(1, len(ran) + 1)]
    assert [e.message.content for e in state.inbox] == fed[ran.rfind("1") + 1 :]
    assert [e.message.content for e in controller.state("w").inbox] == fed


def test_R30_replay_is_identical() -> None:
    kw = {"max_modules_per_tick": 1, "quarantine_after": 1, "max_inbox": 2}
    subs = {"c0": [HOT], "c1": [HOT], "m": [QUIET]}
    feeds = _hot(Q2 | {14: (QUIET, 0.1)})
    runs = [
        _drive(subs, feeds, 30, itertools.count(1.0).__next__, _quarantine_then_rereg, **kw)
        for _ in range(2)
    ]

    assert QUARANTINE_PATH in [e.path for e in runs[0][3].record]
    assert runs[0][3].record == runs[1][3].record
    assert (runs[0][0], runs[0][1]) == (runs[1][0], runs[1][1])
