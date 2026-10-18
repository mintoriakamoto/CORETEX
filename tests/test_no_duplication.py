"""Guard: the shared model must be imported, not re-declared."""
import pathlib
import re

SCREEN = pathlib.Path(__file__).resolve().parent.parent / "screen"

FORBIDDEN = [
    (r"^DAG_ALGOS\s*=", "DAG_ALGOS must come from lib.coinmodel"),
    (r"^OVERHEAD\s*=", "VRAM overhead must come from lib.coinmodel"),
    (r"^def dag_bytes\s*\(", "dag_bytes must come from lib.coinmodel"),
]


def test_no_cli_redeclares_shared_constants():
    offenders = []
    for path in SCREEN.glob("coretex_*.py"):
        text = path.read_text()
        for pattern, why in FORBIDDEN:
            if re.search(pattern, text, re.MULTILINE):
                offenders.append(f"{path.name}: {why}")
    assert not offenders, "duplication found:\n" + "\n".join(offenders)
