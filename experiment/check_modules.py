"""Offline checks for the film. Compile sources and inspect declared module interfaces without imports."""
import ast
import json
from pathlib import Path
import sys


def accepts(args, count):
    positional = len(args.posonlyargs) + len(args.args)
    return (positional - len(args.defaults) <= count
            and (args.vararg is not None or count <= positional)
            and None not in args.kw_defaults)


def check(folder, targets=()):
    root = Path(folder).resolve()
    spec = root/"interfaces.json"
    contracts = {}
    if spec.exists():
        try:
            contracts = json.loads(spec.read_text(encoding="utf-8-sig"))
            if not isinstance(contracts, dict) or any(
                not key.endswith(".py") or not isinstance(exports, dict)
                or any(not name.isidentifier() or type(n) is not int or n < 0 for name,n in exports.items())
                for key,exports in contracts.items()
            ):
                raise ValueError('expected {"tower.py":{"build":2}}')
        except (ValueError, OSError) as exc:
            return [f"interfaces.json: {exc}"]

    sources = {p.relative_to(root).as_posix():p for p in root.rglob("*.py")
               if p.name != "check_modules.py" and p.resolve().is_relative_to(root)}
    names = {Path(t).as_posix() for t in targets} if targets else set(sources) | set(contracts) | {"engine.py"}
    errors = []
    for name in sorted(names):
        if name not in sources:
            errors.append(f"{name}: missing source")
            continue
        try:
            source = sources[name].read_bytes()
            compile(source, name, "exec", dont_inherit=True)
            tree = ast.parse(source, filename=name)
        except SyntaxError as exc:
            errors.append(f"{name}:{exc.lineno}: {exc.msg}")
            continue
        except (OSError, ValueError) as exc:
            errors.append(f"{name}: {exc}")
            continue
        functions = {f.name:f.args for f in tree.body if isinstance(f, ast.FunctionDef)}
        for func,n in contracts.get(name, {}).items():
            if func not in functions or not accepts(functions[func], n):
                errors.append(f"{name}: expected top-level def {func} accepting {n} positional arguments")
    return errors


if __name__ == "__main__":
    problems = check(Path.cwd(), sys.argv[1:])
    if problems:
        print("\n".join(problems[:12]))
        sys.exit(1)
    print("PASS: Python compilation and declared interfaces")
