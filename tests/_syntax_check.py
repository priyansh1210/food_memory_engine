"""Quick parser-only sanity check. Run: python tests/_syntax_check.py"""
import ast
import pathlib

errs = 0
for p in pathlib.Path(__file__).resolve().parents[1].rglob("*.py"):
    s = str(p)
    if "venv" in s or "site-packages" in s:
        continue
    try:
        ast.parse(p.read_text(encoding="utf-8"))
    except SyntaxError as e:
        print(f"SYNTAX ERROR in {p}: {e}")
        errs += 1
print(f"\nChecked Python files. Errors: {errs}")
