#!/usr/bin/env python3
"""
Creates cloudy_runs and tlusty_runs directories.
"""

from pathlib import Path

_ROOT = Path(__file__).resolve().parent

_DIRS = [
    _ROOT / "tlusty_runs" / "auto",
    _ROOT / "tlusty_runs" / "auto_input",
    _ROOT / "tlusty_runs" / "auto_output",
    _ROOT / "tlusty_runs" / "plots",
    _ROOT / "cloudy_runs" / "auto",
    _ROOT / "cloudy_runs" / "auto_input",
    _ROOT / "cloudy_runs" / "auto_output",
    _ROOT / "cloudy_runs" / "plots",
]

_P_FILES = {
    _ROOT / "tlusty_runs" / "params.p": "XGRAD=-2\n",
    _ROOT / "tlusty_runs" / "coolp.p": "ITEK=100, IACC=100\n",
}


def main() -> None:
    for d in _DIRS:
        d.mkdir(parents=True, exist_ok=True)
        print(f"Ensured {d.relative_to(_ROOT)}/")

    for path, contents in _P_FILES.items():
        if path.exists():
            print(f"{path.relative_to(_ROOT)} exists (left unchanged)")
        else:
            path.write_text(contents)
            print(f"Wrote {path.relative_to(_ROOT)}")


if __name__ == "__main__":
    main()
