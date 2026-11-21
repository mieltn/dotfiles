#!/usr/bin/env python3
"""Snapshot selected workstation preferences; never sync credentials or push."""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
PROFILE = "Solarized Light"
PORTABLE = {
    "zprofile": ".zprofile",
    "zshrc": ".zshrc",
    "claude": ".claude/settings.json",
    "codex": ".codex/config.toml",
    "herdr": ".config/herdr/config.toml",
    "omp": ".omp/agent/config.yml",
}
SNAPSHOTS = {name: ROOT / "home" / path for name, path in PORTABLE.items()}
SNAPSHOTS["claude-mcp"] = ROOT / "mcp/claude-user.json"
SNAPSHOTS["terminal"] = ROOT / "terminal/solarized-light.json"
COLOR_FIELDS = ("background color", "normal text color", "bold text color", "cursor color")


def run(*args):
    return subprocess.run(args, cwd=ROOT, check=True, text=True, stdout=subprocess.PIPE).stdout.strip()


def plain_name(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,59}", value):
        raise ValueError("unexpected preference value; review it locally")
    return value


def json_text(value):
    return json.dumps(value, indent=2, sort_keys=True) + "\n"


def terminal_profile():
    result = run("osascript", "-e", f'tell application id "com.apple.Terminal" to tell settings set "{PROFILE}" to return {{{", ".join(COLOR_FIELDS)}}}')
    values = [int(value.strip()) for value in result.split(",")]
    if len(values) != 12 or not all(0 <= value <= 65535 for value in values):
        raise ValueError("unexpected Terminal color response")
    return dict(zip(COLOR_FIELDS, (values[i:i + 3] for i in range(0, 12, 3))))


def _claude_mcp_inventory():
    servers = json.loads((HOME / ".claude.json").read_text()).get("mcpServers", {})
    if not isinstance(servers, dict):
        raise ValueError("expected a Claude user MCP server map")
    inventory = {}
    for name, config in servers.items():
        if not isinstance(config, dict):
            raise ValueError("expected a Claude MCP server object")
        transport = config.get("type")
        if transport is None and "command" in config:
            transport = "stdio"
        inventory[plain_name(name)] = transport if transport in ("stdio", "http", "sse") else "other"
    return inventory


def _mcp_changes(previous, current):
    if not isinstance(previous, dict):
        raise ValueError("expected an MCP inventory object")
    changes = [f"added: {name} ({current[name]})" for name in sorted(current.keys() - previous.keys())]
    changes.extend(f"removed: {name} ({previous[name]})" for name in sorted(previous.keys() - current.keys()))
    changes.extend(
        f"transport: {name}: {previous[name]} -> {current[name]}"
        for name in sorted(current.keys() & previous.keys())
        if current[name] != previous[name]
    )
    return changes


def preference(name):
    if name == "claude-mcp":
        return json_text(_claude_mcp_inventory())
    if name == "terminal":
        return json_text(terminal_profile())
    if name == "omp":
        # JSON is valid YAML; keep only the theme mapping, not OMP credentials or providers.
        return json_text({"theme": {
            mode: plain_name(json.loads(run("omp", "config", "get", f"theme.{mode}", "--json"))["value"])
            for mode in ("dark", "light")
        }})
    path = HOME / PORTABLE[name]
    text = path.read_text()
    if name == "zprofile":
        return text.replace(f"{HOME}/.docker/bin", "$HOME/.docker/bin")
    if name == "zshrc":
        return text
    if name == "claude":
        data = json.loads(text)
        settings = {key: plain_name(data[key]) for key in ("model", "theme") if key in data}
        if isinstance(data.get("voiceEnabled"), bool):
            settings["voiceEnabled"] = data["voiceEnabled"]
        return json_text(settings)
    data = tomllib.loads(text)
    if name == "codex":
        lines = [f"{key} = {json.dumps(plain_name(data[key]))}" for key in ("model", "model_reasoning_effort") if key in data]
        hooks = data.get("features", {}).get("hooks")
        if isinstance(hooks, bool):
            lines.extend(("", "[features]", f"hooks = {str(hooks).lower()}"))
        return "\n".join(lines) + "\n"
    lines = []
    if isinstance(data.get("onboarding"), bool):
        lines.append(f'onboarding = {str(data["onboarding"]).lower()}')
    if "name" in data.get("theme", {}):
        lines.extend(("", "[theme]", f'name = {json.dumps(plain_name(data["theme"]["name"]))}'))
    return "\n".join(lines) + "\n"


def status():
    for name, path in SNAPSHOTS.items():
        changes = []
        try:
            current = preference(name)
            previous = path.read_text() if path.is_file() else None
            if name == "claude-mcp":
                changes = _mcp_changes(json.loads(previous) if previous is not None else {}, json.loads(current))
                state = "different" if changes or previous is None else "same"
            else:
                state = "same" if previous == current else "different"
        except (ValueError, KeyError, OSError, subprocess.CalledProcessError):
            state = "unavailable"
        print(f"{state:12} {name}")
        for change in changes:
            print(f"  {change}")


def packages():
    for option, command in (("formula", ("leaves", "--installed-on-request")), ("cask", ("list", "--cask"))):
        saved = {item.rsplit("/", 1)[-1] for item in run("brew", "bundle", "list", f"--{option}", "--file=Brewfile").splitlines()}
        installed = set(run("brew", *command).splitlines())
        new = sorted(name for name in installed if name.rsplit("/", 1)[-1] not in saved)
        print(f"{option} additions to review: {', '.join(new) or 'none'}")
    print("Brewfile dependencies to install or update, if any:", flush=True)
    return subprocess.run(("brew", "bundle", "check", "--verbose", "--file=Brewfile"), cwd=ROOT).returncode


def apply():
    # Never replace a real file or write through a symlink into another checkout.
    blocked = False
    for source in (ROOT / "home/.gitconfig", *(SNAPSHOTS[name] for name in PORTABLE)):
        target = HOME / source.relative_to(ROOT / "home")
        parents = target.relative_to(HOME).parents
        if target.is_symlink() or any((HOME / path).is_symlink() for path in parents):
            print(f"kept symlink: {target}")
            blocked = True
        elif target.exists():
            if not target.is_file() or target.read_bytes() != source.read_bytes():
                print(f"kept existing: {target}")
                blocked = True
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open("rb") as original, target.open("xb") as destination:
                shutil.copyfileobj(original, destination)
            print(f"installed: {target}")
    return int(blocked)


def terminal_apply():
    colors = json.loads(SNAPSHOTS["terminal"].read_text())
    script = ['tell application id "com.apple.Terminal"', f'if not (exists settings set "{PROFILE}") then make new settings set at end of settings sets with properties {{name:"{PROFILE}"}}', f'set p to settings set "{PROFILE}"']
    for field in COLOR_FIELDS:
        rgb = colors[field]
        if len(rgb) != 3 or any(type(value) is not int or not 0 <= value <= 65535 for value in rgb):
            raise ValueError(f"invalid RGB values for {field}")
        script.append(f"set {field} of p to {{{', '.join(map(str, rgb))}}}")
    script.extend(("set default settings to p", "set startup settings to p", "end tell"))
    run("osascript", "-e", "\n".join(script))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("status", "packages", "apply", "terminal-apply"):
        actions.add_parser(action)
    capture = actions.add_parser("capture", help="update one snapshot for manual Git review")
    capture.add_argument("name", choices=SNAPSHOTS)
    args = parser.parse_args()
    if args.action == "capture":
        path = SNAPSHOTS[args.name]
        path.write_text(preference(args.name))
        print(path.relative_to(ROOT))
    elif args.action == "status":
        status()
    elif args.action == "packages":
        return packages()
    elif args.action == "apply":
        return apply()
    else:
        terminal_apply()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Could not complete {sys.argv[1]}: {type(error).__name__}")
