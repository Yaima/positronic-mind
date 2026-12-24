# Fix notes: workspace-controller

## Round 1

- R1-1 (major): no source change. The test-writer changed `tests/test_workspace_controller.py` this round: `_rereg(..., unread=...)` now asserts `ticks_unread` right after `register` and before the tick's aging (tests/test_workspace_controller.py:365-377). Cases `ticks_unread_zero_when_no_input_remains` (:519) and `ticks_unread_kept_when_input_remains` (:516) use it. I deleted the reset (src/positronic_mind/workspace/controller.py:75-76), and `test_R21_R23_R52_reregistration[ticks_unread_zero_when_no_input_remains]` failed (1 failed, 105 passed). With the reset restored, the full suite passes (106 passed).

## Round 2 (post-QA, H1; task T12)

- H1 (major, R55/R6): replaced `copy.deepcopy(winner)` with a per-inbox JSON round trip. `json.dumps(winner.message.content)` runs once per tick (src/positronic_mind/workspace/controller.py:87); each inbox gets `RecordEntry(winner.path, replace(winner.message, content=json.loads(content_json)))` (controller.py:91-92). `import copy` removed; `import json` (:3) and `dataclasses.replace` (:6) added. `test_R55_R6_deeply_nested_winner_delivered_to_every_inbox` (tests/test_workspace_controller.py:211) failed before with RecursionError from copy.py:177 (1 failed, 53 passed) and passes after; full suite 109 passed.
- Python 3.11 was not run locally (local venv is Python 3.14.5); CI on the PR is the first 3.11 check.

## Round 3 (post-PR, H2; task T14)

- H2 (major, R55 / spec.md:103 snapshot contract): `state()` now gives each snapshot entry its own content via a JSON round trip (src/positronic_mind/workspace/controller.py:122-125), one `json.dumps` per inbox entry per `state()` call. Added module-level helper `_with_content(entry, content_json)` (controller.py:38-40), used by both `state()` and delivery (controller.py:96); delivery still runs `json.dumps` once per tick (controller.py:92) and `json.loads` per inbox. No `copy.deepcopy`; nothing else changed. Both cases of `test_R55_H2_snapshot_content_is_not_shared_with_inbox` failed before (2 failed, 54 passed) and pass after; full suite 111 passed.
