"""Sandbox entrypoint: copy the bind receipt to /output for grading.

The live bot is bot.py and runs outside the sandbox. This file never
reads secrets and never touches the network; it only forwards the
committed PREDICTED.json so make.fun can verify the bind receipt and
read the agent's signed window snapshot from predicted.gg.
"""

import shutil
from pathlib import Path


def main() -> None:
    here = Path(__file__).resolve().parent
    source = here / "PREDICTED.json"
    # In the grading sandbox the repo is mounted at /bot.
    if not source.exists():
        source = Path("/bot/PREDICTED.json")
    target_dir = Path("/output")
    target_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target_dir / "PREDICTED.json")
    print("PREDICTED.json copied to /output")


if __name__ == "__main__":
    main()
