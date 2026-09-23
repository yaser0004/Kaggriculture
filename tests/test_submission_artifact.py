"""The built tarball, unpacked alone, must play a full game from both seats.

The shipped agent is a large third-party file. The failure this guards against is
the one a public notebook documented: an artifact that loads, never raises, and
submits PASS for all 719 turns. So the check is behavioural: both seats finish
`DONE`, the opening action is not a PASS, and a mirror match ties to the coin
(the agent is deterministic, so anything else means hidden state leaks between seats).
"""

import os
import tarfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARBALL = os.path.join(ROOT, "submission.tar.gz")


@pytest.fixture(scope="module")
def unpacked(tmp_path_factory):
    out = tmp_path_factory.mktemp("iso")
    with tarfile.open(TARBALL) as tar:
        names = tar.getnames()
        assert "main.py" in names
        assert all(not n.startswith(("/", "..")) and ".." not in n.split("/") for n in names)
        tar.extractall(out, filter="data")
    return out / "main.py"


def test_mirror_game_is_clean_and_tied(unpacked):
    from kaggle_environments import make

    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": 4242}, debug=False)
    env.run([str(unpacked), str(unpacked)])
    last = env.steps[-1]
    assert [s.status for s in last] == ["DONE", "DONE"]
    assert last[0].reward == last[1].reward and last[0].reward > 3000
    first = env.steps[1][0].action
    assert first.get("market") or (first.get("farmer") or ["PASS"])[0] != "PASS"


def test_tarball_matches_working_tree():
    with tarfile.open(TARBALL) as tar:
        packed = tar.extractfile("main.py").read()
    with open(os.path.join(ROOT, "main.py"), "rb") as fh:
        assert packed == fh.read(), "submission.tar.gz is stale; rebuild it"
