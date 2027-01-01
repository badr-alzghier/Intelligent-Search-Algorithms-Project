"""Package the native Windows app from the active project environment."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def package():
    root = Path(__file__).resolve().parents[1]
    flet = Path(sys.executable).with_name("flet.exe")
    if not flet.is_file():
        raise SystemExit("Run this script with the project's Windows Python environment.")

    # Flet pack clears its own build and dist directories. Isolate those from the project.
    output = root / "dist" / "FITE.exe"
    output.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root, prefix=".fite-pack-") as workdir:
        work = Path(workdir)
        shutil.copyfile(root / "main.py", work / "main.py")
        for folder in ("GUI", "Data", "Algorithms"):
            shutil.copytree(root / folder, work / folder,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        subprocess.run([
            str(flet), "pack", "main.py", "--name", "FITE",
            "--product-name", "FITE", "--file-description", "FITE",
            "--product-version", "0.2.0.0", "--file-version", "0.2.0.0",
            "--add-data", "GUI/assets:GUI/assets",
            "--", "--icon", "NONE",
        ], cwd=work, check=True)
        (work / "dist" / output.name).replace(output)
    print(f"Built {output}")


if __name__ == "__main__":
    package()
