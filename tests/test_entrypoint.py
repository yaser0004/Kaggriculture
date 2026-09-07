"""The function the engine actually calls must be the one we think it calls.

`kaggle_environments.agent.get_last_callable` loads a file agent as

    [v for v in env.values() if callable(v)][-1]

-- the LAST callable defined in the module, *not* the one named `agent`. So any helper
defined below `agent` silently becomes the submission, and nothing else catches it:
the other tests import `main.py` and call `submission.agent(...)` by name, which keeps
passing while the engine runs something else entirely.

That is not hypothetical. A labour-funding guard was added to `agent`, its unit tests
passed, and the full 87-game panel came back byte-identical to the unfixed run -- because
a helper had been defined after `agent` and the engine was calling the helper.
"""

import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUBMISSION = os.path.join(ROOT, "main.py")


def _module_namespace():
    namespace = {}
    with open(SUBMISSION) as fh:
        exec(compile(fh.read(), SUBMISSION, "exec"), namespace)  # noqa: S102 - the engine does this
    return namespace


def test_last_callable_is_agent():
    namespace = _module_namespace()
    last = [name for name, value in namespace.items() if callable(value)][-1]
    assert last == "agent", (
        f"the engine will call {last!r}, not 'agent' -- move `def agent` back to the "
        "bottom of main.py, below every helper")


def test_engine_loader_agrees():
    """Ask the engine's own loader rather than trusting the reimplementation above."""
    try:
        from kaggle_environments.agent import get_last_callable
    except ImportError:  # pragma: no cover
        pytest.skip("kaggle_environments not installed")
    with open(SUBMISSION) as fh:
        loaded = get_last_callable(fh.read(), path=SUBMISSION)
    assert loaded.__name__ == "agent"
