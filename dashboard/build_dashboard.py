"""Generate the standalone, dependency-free GitHub Pages dashboard."""
from pathlib import Path
from html import escape
import argparse

HERE = Path(__file__).resolve().parent


def generate():
    template = (HERE / "template.html").read_text(encoding="utf-8")
    code = (HERE / "sweep_demo.py").read_text(encoding="utf-8")
    assert template.count("__PYTHON_CODE__") == 1
    return template.replace("__PYTHON_CODE__", escape(code, quote=False)) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = HERE / "index.html"
    result = generate()
    if args.check:
        if output.read_text(encoding="utf-8") != result:
            raise SystemExit("Dashboard is stale: run python dashboard/build_dashboard.py")
        print("Dashboard is reproducible.")
    else:
        output.write_text(result, encoding="utf-8")
