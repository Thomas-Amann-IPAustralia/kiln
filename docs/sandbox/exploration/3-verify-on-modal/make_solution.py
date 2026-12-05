"""Builds the synthetic solution for one smoke test of `kiln verify --runner modal` (D-025).

The tests' synthetic solution (`tests/solution.py`) runs its steps with this machine's
interpreter by absolute path, which a sandbox does not have. This is the same solution with
`python3` and short timeouts: a check that compiles, a ticket the loop's commit meets, and one
it does not. Placeholder text throughout. Run from Kiln's root:
`PYTHONPATH=. uv run python docs/sandbox/exploration/3-verify-on-modal/make_solution.py FOLDER`.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from tests.gitrepo import Repo
from tests.solution import FITNESS, FITNESS_TEXT, GREETING, RIGHT, WRONG, write_plan, write_tickets

FAREWELL = "council/fitness/check_farewell.py"
FAREWELL_TEXT = '''"""Placeholder fitness function: the farewell names the person."""
import sys

sys.path.insert(0, "src")
from greeting import farewell

assert farewell("Placeholder") == "Goodbye, Placeholder."
'''
PLAN: dict[str, Any] = {
    "version": 1,
    "consulted_experts": ["solution_architect", "ux_designer"],
    "contracts": [{"id": "ux", "owner": "ux_designer", "path": "council/contracts/ux.yaml"}],
    "review": {"reviewer": "placeholder-model", "findings": []},
    "estimate": {"build_usd": 1, "run_usd_per_month": 1},
    "packet": "council/g2-packet.md",
}


def step(path: str, description: str) -> dict[str, Any]:
    return {"description": description, "run": ["python3", path], "timeout_seconds": 60}


TICKETS: dict[str, Any] = {
    "version": 1,
    "checks": [
        {
            "name": "compiles",
            "run": ["python3", "-m", "compileall", "-q", "src"],
            "timeout_seconds": 60,
        }
    ],
    "read_only": [],
    "tickets": [
        {
            "id": "TKT-0001",
            "title": "Placeholder greeting",
            "description": "Placeholder: greet a person by name.",
            "contract": "ux",
            "steps": [step(FITNESS, "The greeting names the person.")],
        },
        {
            "id": "TKT-0002",
            "title": "Placeholder farewell",
            "description": "Placeholder: say goodbye to a person by name.",
            "contract": "ux",
            "steps": [step(FAREWELL, "The farewell names the person.")],
        },
    ],
}


def main(folder: Path) -> None:
    folder.mkdir(parents=True)
    repo = Repo(folder)
    write_plan(repo, PLAN)
    repo.write("council/contracts/ux.yaml", "placeholder: true\n")
    write_tickets(repo, TICKETS)
    repo.write(FITNESS, FITNESS_TEXT)
    repo.write(FAREWELL, FAREWELL_TEXT)
    repo.write(GREETING, WRONG)
    repo.commit("the build contract")
    repo.branch("loop")
    repo.write(GREETING, RIGHT)
    print(repo.commit("the loop greets by name, and has not said goodbye"))  # noqa: T201


if __name__ == "__main__":
    main(Path(sys.argv[1]))
