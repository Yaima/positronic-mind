# Fix notes: workspace-controller

## Round 1

- R1-1 (major): no source change. The test-writer changed `tests/test_workspace_controller.py` this round: `_rereg(..., unread=...)` now asserts `ticks_unread` right after `register` and before the tick's aging (tests/test_workspace_controller.py:365-377). Cases `ticks_unread_zero_when_no_input_remains` (:519) and `ticks_unread_kept_when_input_remains` (:516) use it. I deleted the reset (src/positronic_mind/workspace/controller.py:75-76), and `test_R21_R23_R52_reregistration[ticks_unread_zero_when_no_input_remains]` failed (1 failed, 105 passed). With the reset restored, the full suite passes (106 passed).

## Round 2 (post-QA, H1; task T12)

- H1 (major, R55/R6): replaced `copy.deepcopy(winner)` with a per-inbox JSON round trip. `json.dumps(winner.message.content)` runs once per tick (src/positronic_mind/workspace/controller.py:87); each inbox gets `RecordEntry(winner.path, replace(winner.message, content=json.loads(content_json)))` (controller.py:91-92). `import copy` removed; `import json` (:3) and `dataclasses.replace` (:6) added. `test_R55_R6_deeply_nested_winner_delivered_to_every_inbox` (tests/test_workspace_controller.py:211) failed before with RecursionError from copy.py:177 (1 failed, 53 passed) and passes after; full suite 109 passed.
- Python 3.11 was not run locally (local venv is Python 3.14.5); CI on the PR is the first 3.11 check.
