"""Suggest a Python depot path on the drive with the most free space."""
from __future__ import annotations

import shutil
from pathlib import Path


def main() -> None:
    candidates = []
    for letter in "DEFGHIJKLMNOPQRSTUVWXYZC":
        root = Path(f"{letter}:/")
        if root.exists():
            try:
                usage = shutil.disk_usage(root)
                candidates.append((usage.free, root))
            except Exception:
                pass
    if not candidates:
        print(str(Path.home() / "PythonDepot"))
        return
    _free, root = max(candidates, key=lambda x: x[0])
    print(str(root / "PythonDepot"))


if __name__ == "__main__":
    main()
