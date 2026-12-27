import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("typer", reason="the developer tools need the dev extra")

ROOT = Path(__file__).resolve().parents[3]
CODE = """
import subprocess, sys
sys.path.append(sys.argv[1])
import vecscript_tools
import vecscript
print(vecscript.__file__)
sys.stdout.flush()
subprocess.run([sys.executable, "-c", "import vecscript; print(vecscript.__file__)"], check=True)
"""


def test_developer_tools_and_their_processes_import_this_checkout(tmp_path: Path) -> None:
    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    done = subprocess.run([sys.executable, "-c", CODE, str(ROOT / "scripts")], cwd=tmp_path, env=env,
                          capture_output=True, text=True, check=True)
    found = [Path(line).resolve() for line in done.stdout.split("\n") if line.strip()]
    assert found == [ROOT / "vecscript" / "__init__.py"] * 2
