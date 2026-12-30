"""Portable shared check: links, workflow routes, instructions, tool listing, dependency direction, lint, tests."""

import ast
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]


def fail(message: str) -> None: raise SystemExit(f"check failed: {message}")


def validate_relative_links() -> None:
    link = re.compile(r"\[[^]]+\]\(([^)]+)\)")
    image = re.compile(r'<img[^>]*\bsrc="([^"]+)"')
    for path in ROOT.rglob("*.md"):
        parts = path.relative_to(ROOT).parts
        if parts[:2] == (".maintainer", "local") or any(part.startswith(".") and part != ".maintainer" for part in parts): continue
        text = path.read_text(encoding="utf-8")
        for target in link.findall(text) + image.findall(text):
            destination = target.split("#", 1)[0]
            if destination and not destination.startswith(("https://", "http://", "mailto:")) and not (path.parent / destination).exists(): fail(f"dead relative link: {path.relative_to(ROOT)} -> {target}")


def validate_workflow_routes(root: Path | None = None) -> None:
    root = root or ROOT
    guide = (root / "AGENT_GUIDE.md").read_text(encoding="utf-8")
    routed = {target.split("#", 1)[0] for target in re.findall(r"\[[^]]+\]\(([^)]+)\)", guide)}
    for path in sorted((root / "workflows").glob("*.md")):
        if f"workflows/{path.name}" not in routed: fail(f"workflow not linked from AGENT_GUIDE.md: workflows/{path.name}")
    for path in sorted((root / "calculators" / "steps").glob("*.md")):
        listing = (root / "calculators" / "README.md").read_text(encoding="utf-8")
        if f"calculators/steps/{path.name}" not in routed and f"](steps/{path.name}" not in listing: fail(f"calculator page not linked from AGENT_GUIDE.md or calculators/README.md: calculators/steps/{path.name}")
    for path in sorted((root / "skills").glob("*/SKILL.md")):
        route = path.relative_to(root).as_posix()
        if route not in routed:
            fail(f"skill not linked from AGENT_GUIDE.md: {route}")


def validate_skill_discovery(root: Path | None = None) -> None:
    """Both host folders advertise the same skills and point to the shared instructions."""
    root = root or ROOT
    canonical = {}
    for path in (root / "skills").glob("*/SKILL.md"):
        name = path.parent.name
        header, sep, _ = path.read_text(encoding="utf-8").partition("\n---\n")
        if not sep or not re.fullmatch(rf"---\nname: {re.escape(name)}\ndescription: \S.*", header):
            fail(f"invalid discovery header: {path}")
        canonical[name] = header
    for host in (".agents", ".claude"):
        wrappers = {p.parent.name: p for p in (root / host / "skills").glob("fieldcraft-*/SKILL.md")}
        mismatch = sorted(canonical.keys() ^ wrappers.keys())
        if mismatch:
            fail(f"{host} skills differ from canonical skills: {mismatch}")
        for name, wrapper in wrappers.items():
            metadata, _, body = wrapper.read_text(encoding="utf-8").partition("\n---\n")
            if metadata != canonical[name]:
                fail(f"discovery header differs from canonical skill: {wrapper}")
            links = re.findall(r"\[[^]]+\]\(([^)]+)\)", body)
            if links != [f"../../../skills/{name}/SKILL.md"]:
                fail(f"wrong canonical skill link: {wrapper}")


def validate_instruction_files() -> None:
    if not (ROOT / "AGENTS.md").is_file() or (ROOT / "CLAUDE.md").read_text(encoding="utf-8").strip() != "@AGENTS.md": fail("shared contributor instructions invalid")


def validate_tool_listing() -> None:
    """Every registered calculator, engine ones included, is named in backticks in calculators/README.md."""
    from ohmni_fieldcraft.services.tools import TOOLS
    listed = set(re.findall(r"`([a-z][a-z0-9-]+)`", (ROOT / "calculators" / "README.md").read_text(encoding="utf-8")))
    missing = sorted(set(TOOLS) - listed)
    if missing: fail(f"calculators missing from calculators/README.md: {missing}")


def _module_name(package: Path, path: Path) -> str: return ".".join(path.relative_to(package.parent).with_suffix("").parts)


def _imports(package: Path, path: Path) -> set[str]:
    name, tree, found = _module_name(package, path), ast.parse(path.read_text(encoding="utf-8")), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): found.update(alias.name for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parent = name.split(".")[:-node.level]
                base = ".".join(parent + ([base] if base else []))
            if base and node.module:
                found.add(base)
                found.update(f"{base}.{alias.name}" for alias in node.names)
            if base and not node.module:
                found.update(f"{base}.{alias.name}" for alias in node.names)
    return found


def validate_architecture(root: Path | None = None) -> None:
    root = root or ROOT
    package = root / "src" / "ohmni_fieldcraft"; modules = {_module_name(package, path) for path in package.rglob("*.py")}; graph = {module: set() for module in modules}; layers = {"contracts": 0, "services": 2, "cli": 3}
    def layer(module: str) -> int: return next((value for key, value in layers.items() if f".{key}." in f".{module}."), 2)
    for path in package.rglob("*.py"):
        module = _module_name(package, path)
        for imported in _imports(package, path):
            if imported.startswith("ohmni_fieldcraft"):
                candidates = {item for item in modules if item == imported}
                package_init = f"{imported}.__init__"
                if package_init in modules:
                    candidates.add(package_init)
                graph[module].update(candidates)
                if layer(imported) > layer(module): fail(f"outward dependency: {module} -> {imported}")
    visiting, visited = set(), set()
    def walk(module: str) -> None:
        if module in visiting: fail(f"dependency cycle: {module}")
        if module not in visited:
            visiting.add(module)
            for edge in graph[module]: walk(edge)
            visiting.remove(module); visited.add(module)
    for module in graph: walk(module)


def run(command: list[str]) -> None: subprocess.run(command, cwd=ROOT, check=True)


def in_git_checkout(root: Path | None = None) -> bool:
    """A downloaded ZIP has no Git history, so the whitespace check has nothing to compare."""
    try: result = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root or ROOT, capture_output=True, text=True, check=False)
    except FileNotFoundError: return False
    return result.returncode == 0 and result.stdout.strip() == "true"


def main() -> None:
    validate_skill_discovery()
    validate_relative_links(); validate_workflow_routes(); validate_instruction_files(); validate_architecture(); validate_tool_listing()
    run([sys.executable, "-m", "ruff", "check", "."]); run([sys.executable, "-m", "pytest"])
    if in_git_checkout(): run(["git", "diff", "--check"])
    else: print("Skipped the whitespace check: this copy has no Git history (for example, a downloaded ZIP).")
    print("Fieldcraft checks passed")


if __name__ == "__main__": main()
