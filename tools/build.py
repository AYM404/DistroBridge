"""Create a standalone zipapp from the local package, without build dependencies."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys
import zipapp

root = Path(__file__).resolve().parents[1]
destination = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "dist" / "distrobridge.pyz"
destination.parent.mkdir(parents=True, exist_ok=True)
with TemporaryDirectory() as work:
    for license_file in ("LICENSE", "LICENSE-APACHE"):
        shutil.copyfile(root / license_file, Path(work) / license_file)
    shutil.copytree(root / "distrobridge", Path(work) / "distrobridge",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (Path(work) / "__main__.py").write_text(
        "from distrobridge.cli import main\nraise SystemExit(main())\n", encoding="utf-8")
    zipapp.create_archive(work, target=destination, interpreter="/usr/bin/env python3", compressed=True)
print(destination)
