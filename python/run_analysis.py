#!/usr/bin/env python3
"""
Run WECA MATSim analysis pipeline using config_analysis.yaml.
Config is resolved relative to this script's directory so it works from any cwd.
"""
import argparse
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None


def get_config_path(override: str | None = None) -> Path:
    """Resolve config path: --config arg > script_dir/config_analysis.yaml > cwd."""
    if override:
        p = Path(override)
        if p.exists():
            return p.resolve()
        raise FileNotFoundError(f"Config file not found: {override}")

    # Prefer config next to this script (works regardless of cwd)
    script_dir = Path(__file__).resolve().parent
    script_config = script_dir / "config_analysis.yaml"
    if script_config.exists():
        return script_config

    # Fallback: current working directory
    cwd_config = Path.cwd() / "config_analysis.yaml"
    if cwd_config.exists():
        return cwd_config

    raise FileNotFoundError(
        f"File can't be found: config_analysis.yaml\n"
        f"  Looked in: {script_config}\n"
        f"  And in cwd: {cwd_config}\n"
        f"  Create config_analysis.yaml in the script directory or pass --config path/to/config_analysis.yaml"
    )


def load_config(path: Path) -> dict:
    """Load YAML config."""
    if yaml is None:
        raise ImportError("PyYAML required: pip install pyyaml")
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def main():
    parser = argparse.ArgumentParser(description="Run WECA analysis from config_analysis.yaml")
    parser.add_argument("--config", "-c", help="Path to config file (default: next to script)")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without running")
    args = parser.parse_args()

    try:
        config_path = get_config_path(args.config)
    except FileNotFoundError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)

    config = load_config(config_path)
    base = Path(config.get("base_dir", ".")).expanduser().resolve()
    script_dir = Path(__file__).resolve().parent

    # Paths from config with fallbacks
    ticketing = base / config.get("ticketing", "all_ops_ticketer_feb_wk1.csv")
    network = base / config.get("network", "WofEnet/WofEnet.xml")
    population = base / config.get("population", "bus6or7/bus6or7_5k.xml")
    output_dir = config.get("output_dir", ".")
    if not Path(output_dir).is_absolute():
        output_dir = str(script_dir / output_dir)

    scripts = config.get("scripts", [])
    if not scripts:
        # Default pipeline
        scripts = [
            ("ticketing_analysis.py", [str(ticketing), "-o", output_dir]),
            ("map_stops_vs_network.py", [str(ticketing), str(network), "-o", str(Path(output_dir) / "stops_network_boundary.html")]),
            ("apply_dp_population.py", [str(population), "-o", output_dir, "-e", "0.5", "1.0", "5.0"]),
            ("apply_kanonymity_ticketing.py", [str(ticketing), "-o", output_dir]),
            ("create_dashboard.py", ["--ticketing", str(ticketing), "--network", str(network), "--output-dir", output_dir, "-o", "weca_dashboard.html"]),
        ]

    for i, item in enumerate(scripts, 1):
        if isinstance(item, dict):
            script = item.get("script", "")
            extra = item.get("args", [])
        else:
            script, extra = item[0], item[1] if len(item) > 1 else []
        script_path = script_dir / script if not Path(script).is_absolute() else Path(script)
        if not script_path.exists():
            print(f"[{i}] Skipping {script} (not found)", file=sys.stderr)
            continue
        cmd = [sys.executable, str(script_path)] + [str(a) for a in extra]
        print(f"[{i}] {' '.join(cmd)}")
        if not args.dry_run:
            subprocess.run(cmd, cwd=script_dir, check=False)

    print("Done.")


if __name__ == "__main__":
    main()
