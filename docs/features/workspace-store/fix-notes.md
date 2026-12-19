# Fix notes: workspace-store

## Round 1

- R1-1 (major, R47): no source change. test-writer added case `post_not_in_path_action_set` (tests/test_workspace_store.py:173, fixture path `amend/only` registered with ["amend"] at tests/test_workspace_store.py:158). It passes against the existing action-set check at src/positronic_mind/workspace/store.py:117-118; a direct call to `_check_action('amend/only', 'post', frozenset({'amend'}))` raises `RejectionError: action 'post' not declared for path 'amend/only'`, the line-118 message, not the Phase 0 line-116 message.
