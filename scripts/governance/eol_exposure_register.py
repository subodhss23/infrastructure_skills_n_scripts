#!/usr/bin/env python3
"""Register end-of-life OS, runtime, base-image, and package components.

Joins an asset inventory with lifecycle dates, lists expired or soon-to-expire
components with service and owner, and reports unknown EOL dates. Read-only
lifecycle risk; it is not a CVE scanner.

Example:
    python3 scripts/eol_exposure_register.py --inventory inventory.json --soon-days 180
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path

__version__ = "1.0.0"


@dataclass(frozen=True)
class Exposure:
    severity: str
    code: str
    asset: str
    service: str
    owner: str
    component: str
    version: str
    kind: str
    eol: str | None
    days_remaining: int | None


def _date(value: object) -> date | None:
    if isinstance(value, date):
        return value
    if not value:
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def inventory_records(payload: object) -> list[dict]:
    assets = payload.get("assets") if isinstance(payload, dict) else None
    if not isinstance(assets, list) or not all(isinstance(item, dict) for item in assets):
        raise ValueError("inventory must contain an assets list")
    return assets


def build_register(assets: list[dict], *, today: date, soon_days: int = 180) -> list[Exposure]:
    exposures: list[Exposure] = []
    cutoff = today + timedelta(days=soon_days)
    for index, asset in enumerate(assets):
        asset_id = str(asset.get("id") or f"asset-{index + 1}")
        service = str(asset.get("service") or "unknown")
        owner = str(asset.get("owner") or "unknown")
        if owner == "unknown":
            exposures.append(
                Exposure("error", "owner-missing", asset_id, service, owner, "(asset)", "", "asset", None, None)
            )
        components = asset.get("components")
        if not isinstance(components, list):
            exposures.append(
                Exposure("warning", "components-missing", asset_id, service, owner, "(asset)", "", "asset", None, None)
            )
            continue
        for component in components:
            if not isinstance(component, dict):
                continue
            name = str(component.get("name") or "unknown")
            version = str(component.get("version") or "")
            kind = str(component.get("type") or "component")
            eol_date = _date(component.get("eol"))
            if eol_date is None:
                exposures.append(
                    Exposure("warning", "eol-unknown", asset_id, service, owner, name, version, kind, None, None)
                )
                continue
            remaining = (eol_date - today).days
            if remaining < 0:
                severity, code = "error", "eol"
            elif eol_date <= cutoff:
                severity, code = "warning", "eol-soon"
            else:
                continue
            exposures.append(
                Exposure(severity, code, asset_id, service, owner, name, version, kind, eol_date.isoformat(), remaining)
            )
    return sorted(exposures, key=lambda item: (item.days_remaining if item.days_remaining is not None else 999999, item.asset, item.component))


def summarize(exposures: list[Exposure]) -> dict[str, int]:
    return {
        "eol": sum(1 for item in exposures if item.code == "eol"),
        "eol_soon": sum(1 for item in exposures if item.code == "eol-soon"),
        "eol_unknown": sum(1 for item in exposures if item.code == "eol-unknown"),
        "owner_missing": sum(1 for item in exposures if item.code == "owner-missing"),
    }


def render_human(exposures: list[Exposure]) -> str:
    summary = summarize(exposures)
    lines = [
        "EOL exposure register: "
        f"{summary['eol']} expired, {summary['eol_soon']} soon, {summary['eol_unknown']} unknown, {summary['owner_missing']} without owner"
    ]
    for item in exposures:
        lines.append(
            f"  [{item.severity}] {item.asset} ({item.service}/{item.owner}) "
            f"{item.component} {item.version} {item.kind}: {item.code} eol={item.eol or 'unknown'}"
            + (f" ({item.days_remaining} days)" if item.days_remaining is not None else "")
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Join an asset/component inventory with lifecycle dates and report "
            "EOL or soon-EOL exposure. Read-only; not a CVE scanner."
        ),
        epilog="Exit codes: 0 = no exposures, 1 = exposures/findings or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--inventory", type=Path, required=True, help="asset/component lifecycle inventory JSON")
    parser.add_argument("--today", type=date.fromisoformat, help="override today (YYYY-MM-DD)")
    parser.add_argument("--soon-days", type=int, default=180, help="warn this many days before EOL (default: 180)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        payload = json.loads(args.inventory.read_text(encoding="utf-8"))
        assets = inventory_records(payload)
        exposures = build_register(assets, today=args.today or date.today(), soon_days=args.soon_days)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"eol_exposure_register: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"summary": summarize(exposures), "exposures": [asdict(item) for item in exposures]}, indent=2, sort_keys=True))
    else:
        print(render_human(exposures))
    return 1 if exposures else 0


if __name__ == "__main__":
    raise SystemExit(main())
