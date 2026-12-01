#!/usr/bin/env python3
"""Sync official OpenAI ChatGPT Voice IP ranges into Clash/Mihomo/Stash/Loon rulesets.

Source of truth: https://openai.com/chatgpt-voice.json
Outputs:
  - openai-voice.list       (Mihomo/Clash format: text, behavior: ipcidr)
  - openai-voice.yaml       (Mihomo/Clash/Stash format: yaml, behavior: ipcidr)
  - openai-voice-loon.list  (Loon [Remote Rule] IP-CIDR/IP-CIDR6,no-resolve)
  - openai-voice.json       (Normalized snapshot metadata)
  - openai-voice.mrs        (Compiled binary ruleset if --mihomo binary is provided)
"""
from __future__ import annotations

import argparse
import datetime
import ipaddress
import json
import subprocess
import tempfile
import urllib.request
from pathlib import Path

URL = "https://openai.com/chatgpt-voice.json"
MIN_PREFIXES = 50


def fetch_official() -> tuple[str, list[str]]:
    req = urllib.request.Request(
        URL,
        headers={"User-Agent": "openai-voice-rules-sync/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)

    creation_time = str(data.get("creationTime") or "")
    raw_entries = data.get("prefixes")
    if not isinstance(raw_entries, list) or len(raw_entries) < MIN_PREFIXES:
        raise SystemExit(
            f"Safety abort: expected >= {MIN_PREFIXES} prefixes, got {len(raw_entries) if isinstance(raw_entries, list) else type(raw_entries)}"
        )

    nets: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
    for item in raw_entries:
        cidr = item.get("ipv4Prefix") or item.get("ipv6Prefix")
        if not cidr:
            continue
        net = ipaddress.ip_network(cidr, strict=False)
        min_mask = 16 if net.version == 4 else 32
        if net.prefixlen < min_mask:
            raise SystemExit(f"Safety abort: overly broad prefix {net}")
        nets.append(net)

    v4 = [str(n) for n in ipaddress.collapse_addresses(n for n in nets if n.version == 4)]
    v6 = [str(n) for n in ipaddress.collapse_addresses(n for n in nets if n.version == 6)]
    prefixes = v4 + v6
    if len(prefixes) < MIN_PREFIXES:
        raise SystemExit(f"Safety abort: collapsed count too small ({len(prefixes)})")
    return creation_time, prefixes


def write_outputs(root: Path, creation_time: str, prefixes: list[str], mihomo: str | None) -> None:
    header_lines = [
        f"# Source: {URL}",
        f"# creationTime: {creation_time}",
        f"# count: {len(prefixes)}",
    ]

    # 1. Plain text (Mihomo format: text, behavior: ipcidr)
    list_path = root / "openai-voice.list"
    list_path.write_text("\n".join([*header_lines, *prefixes]) + "\n", encoding="utf-8")

    # 2. YAML (Mihomo/Stash format: yaml, behavior: ipcidr)
    yaml_lines = [*header_lines, "payload:", *[f"  - '{p}'" for p in prefixes]]
    (root / "openai-voice.yaml").write_text("\n".join(yaml_lines) + "\n", encoding="utf-8")

    # 3. Loon [Remote Rule] format
    loon_lines = [
        *header_lines,
        *[f"{'IP-CIDR6' if ':' in p else 'IP-CIDR'},{p},no-resolve" for p in prefixes],
    ]
    (root / "openai-voice-loon.list").write_text("\n".join(loon_lines) + "\n", encoding="utf-8")

    # 4. Normalized JSON snapshot (only update checkedOn when prefixes/creationTime change)
    json_path = root / "openai-voice.json"
    old_checked = None
    if json_path.exists():
        old = json.loads(json_path.read_text(encoding="utf-8"))
        if old.get("prefixes") == prefixes and old.get("creationTime") == creation_time:
            old_checked = old.get("checkedOn")
    checked_on = old_checked or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    snapshot = {
        "source": URL,
        "creationTime": creation_time,
        "checkedOn": checked_on,
        "count": len(prefixes),
        "prefixes": prefixes,
    }
    json_path.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")

    # 5. Binary MRS ruleset (compiled & round-trip verified via Mihomo)
    if mihomo:
        mrs_path = root / "openai-voice.mrs"
        subprocess.run(
            [mihomo, "convert-ruleset", "ipcidr", "text", str(list_path), str(mrs_path)],
            check=True,
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            verify_txt = Path(tmpdir) / "verify.txt"
            subprocess.run(
                [mihomo, "convert-ruleset", "ipcidr", "mrs", str(mrs_path), str(verify_txt)],
                check=True,
            )
            decoded = [
                line.strip()
                for line in verify_txt.read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.startswith("#")
            ]
            if set(decoded) != set(prefixes):
                raise SystemExit(
                    f"MRS round-trip verification failed: expected {len(prefixes)}, got {len(decoded)}"
                )
        print(f"Compiled & verified {mrs_path.name} ({mrs_path.stat().st_size} bytes, {len(decoded)} CIDRs)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--mihomo", default=None, help="Path to mihomo binary to build openai-voice.mrs")
    args = parser.parse_args()

    creation_time, prefixes = fetch_official()
    write_outputs(args.root, creation_time, prefixes, args.mihomo)
    print(f"Synced {len(prefixes)} collapsed CIDRs (creationTime={creation_time})")


if __name__ == "__main__":
    main()
