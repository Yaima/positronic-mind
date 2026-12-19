# Data model: workspace-store

Every structure here is **in memory only** (R16, R32). Nothing is persisted, so there are no
tables, files, or migrations. The entities are new; `src/positronic_mind/workspace/__init__.py:1`
holds only a docstring today. `Message`'s field set is a frozen contract that
`workspace-controller` and every later module depend on (R4; `prd.md` "Rollout and migration").
All types live in `src/positronic_mind/workspace/store.py` (`spec.md`, Public interface).

The model has two layers (R51, task-list gate 2026-12-19):
- **Stored form**: the private `_StoredEntry`, which keeps `content` as its encoded strict-JSON
  string.
- **Read form**: the public `RecordEntry` and `Message`, built fresh, with `content` decoded, on
  every read of `record` or `candidates`.

## Entities

### _StoredEntry (private, frozen, slotted dataclass): R15, R40, R44, R51
| field | type | null | key/index | notes |
|---|---|---|---|---|
| path | `str` | no | — | the partition the write targeted |
| source | `str` | no | — | module name (R44) or `ENGINE_SOURCE = "engine"` (R49) |
| content_json | `str` | no | — | `json.dumps(content, allow_nan=False)`; strict JSON with `str` keys at every depth, decoded once at write time to prove it decodes (R50, R51) |
| confidence | `float` | no | — | `[0.0, 1.0]`; an `int` input is converted to `float` (R24) |
| salience | `float` | no | — | as `confidence` |
| timestamp | `float` | no | — | from the injected clock, default `time.time` (R40) |

Position in the internal list is the order key (write order, R15). There is no id field. This
type never leaves the store.

### Message (public, frozen, slotted dataclass, read form): R4, R51
| field | type | null | key/index | notes |
|---|---|---|---|---|
| source | `str` | no | — | copied from `_StoredEntry.source` |
| content | `object` (strict-JSON value: `dict[str, …]`, `list`, `str`, `int`, `float`, `bool`, `None`) | yes (JSON `null`) | — | `json.loads(content_json)`, a fresh object on every read; tuples come back as lists |
| confidence | `float` | no | — | |
| salience | `float` | no | — | the controller's raw salience |
| timestamp | `float` | no | — | |

No other field exists. `ticks_unread` is controller state (R4).

### RecordEntry (public, frozen, slotted dataclass, read form): R15, R22, R41
| field | type | null | key/index | notes |
|---|---|---|---|---|
| path | `str` | no | — | kept beside the message, not inside it (R4) |
| message | `Message` | no | — | |

### ModuleRegistration (public, frozen, slotted dataclass): R1, R42
| field | type | null | key/index | notes |
|---|---|---|---|---|
| writes | `frozenset[str]` | no | — | paths the module may write (R37); membership only |
| subscribes | `frozenset[str]` | no | — | retained for the controller (R1); membership only |

### Store-internal collections
| collection | type | key | notes |
|---|---|---|---|
| `_schemas` | `dict[str, frozenset[str]]` | path (unique) | path → declared actions (R47). Pre-registered: `workspace/error`, `workspace/quarantine` → `{"post"}` (R38). Write-once per key (R48). Exposed read-only as `schemas`. A declared action other than `post` is storable, but no Phase 0 write may use it (R47). |
| `_modules` | `dict[str, ModuleRegistration]` | module name (unique; `"engine"` forbidden, R49) | replaced on re-registration (R42); insertion order kept. Exposed read-only as `modules`. |
| `_record` | `list[_StoredEntry]` | list index | append-only; no removal operation (R41). `record` decodes all entries into a new tuple of `RecordEntry`. `candidates` decodes the entries whose path is not reserved (R22, R41, R51). |

The payload is not stored. It is a `Mapping[str, object]` argument whose key set must be exactly
`{content, confidence, salience}` (R2, R50).

## Relations
| from | to | cardinality | via |
|---|---|---|---|
| _StoredEntry | RecordEntry / Message | 1 : N (one per read) | decoded on each `record`/`candidates` read; read objects are never retained by the store (R51) |
| _StoredEntry | schema (`_schemas` key) | N : 1 | `path` (exists at write time; never removed, R48) |
| _StoredEntry | ModuleRegistration | N : 0..1 | `source` = module name; 0 for `"engine"`. Not a live reference: re-registration (R42) does not alter stored entries |
| ModuleRegistration | schema | N : M | `writes` paths; a declared path may have no schema yet (R46) |

## Diagram
```mermaid
erDiagram
    STORE ||--o{ STORED_ENTRY : "appends (write order)"
    STORE ||--|{ PATH_SCHEMA : "registers (2 reserved at construction)"
    STORE ||--o{ MODULE_REGISTRATION : "registers by name"
    STORED_ENTRY ||--o{ RECORD_ENTRY : "decoded fresh per read"
    RECORD_ENTRY ||--|| MESSAGE : holds
    STORED_ENTRY }o--|| PATH_SCHEMA : "path"
    STORED_ENTRY }o--o| MODULE_REGISTRATION : "source = name (engine: none)"

    STORED_ENTRY {
        str path
        str source
        str content_json
        float confidence
        float salience
        float timestamp
    }
    MESSAGE {
        str source
        object content
        float confidence
        float salience
        float timestamp
    }
    RECORD_ENTRY {
        str path
        Message message
    }
    PATH_SCHEMA {
        str path PK
        frozenset actions
    }
    MODULE_REGISTRATION {
        str name PK
        frozenset writes
        frozenset subscribes
    }
```

## Migration plan
- Forward: none. This adds new in-process types and no stored data (R16, R32).
- Rollback: revert the branch. No data exists to undo.
- Backfill: none. No prior records exist.
- Rollout (old code vs new schema): nothing imports `positronic_mind.workspace` today (reuse grep
  in `spec.md` Evidence → exit 1), so no old code path exists. Within this feature, T2 may hold
  a decoded `Message` directly. T4 replaces that internal storage with `_StoredEntry` (R51) before
  any consumer exists. The forward constraint is `Message`'s five frozen fields (R4).

## Evidence
- `docs/features/workspace-store/prd.md` at blob `fb47236b783038b75b9c4ce088cc1c5f5a6eae92`:
  rows `:46-68`, `:93-99`, "Data and permissions", "Rollout and migration".
- `decisions.md:739-end`: the task-list gate and its superseding answer (R51 storage form, R24
  int conversion, R47 post-only).
- `src/positronic_mind/workspace/__init__.py:1`: one docstring, no types.
- The reuse grep over `src tests --include='*.py'` → exit 1 (see `spec.md` Evidence).
- Not found: any existing schema, migration directory, ORM, or persisted store in the repo.
