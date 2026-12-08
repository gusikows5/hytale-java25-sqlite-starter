#!/usr/bin/env python3
"""
Hytale Java 25 Plugin JAR & Tebex Webhook Security Auditor (100% Python 3 Standard Library).
Built by OrbisForge Studio — https://gusikows5.github.io/orbisforge/

Commands:
  1. audit-jar <path/to/plugin.jar>
     - Verifies manifest.json Main entrypoint exists inside the JAR
     - Verifies first-party .class files target Java 25 (major_version == 69)
     - Detects fatal org/slf4j/** shading collisions with HytaleServer's logger
     - Detects broken relocated org.sqlite packages that break native .so/.dll JNI loading
     - Detects accidentally shaded com/hypixel/hytale/** server classes
  2. audit-tebex <path/to/tebex_commands.json>
     - Checks command templates for unsafe shell/command injection tokens
     - Verifies presence of chargeback / refund revocation commands
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List


DANGEROUS_CMD_PATTERNS = [
    (re.compile(r"[;&|`$]"), "Shell metacharacter (;, &, |, `, $) inside command template"),
    (re.compile(r"\r|\n"), "Newline injection character inside command template"),
]


def audit_jar(jar_path: Path, expected_major: int = 69) -> Dict[str, Any]:
    issues: List[str] = []
    warnings: List[str] = []
    stats = {
        "jar": str(jar_path),
        "total_entries": 0,
        "first_party_classes": 0,
        "java25_classes": 0,
        "slf4j_entries": 0,
        "hypixel_entries": 0,
        "sqlite_entries": 0,
        "relocated_sqlite_entries": 0,
        "manifest_present": False,
        "main_class": None,
    }

    if not jar_path.exists():
        return {"compliant": False, "issues": [f"JAR not found: {jar_path}"], "warnings": [], "stats": stats}

    with zipfile.ZipFile(jar_path, "r") as zf:
        names = zf.namelist()
        stats["total_entries"] = len(names)

        first_party_prefix = ""
        if "manifest.json" not in names:
            issues.append("Missing root manifest.json required by Hytale Server PluginManager")
        else:
            stats["manifest_present"] = True
            try:
                manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                main_cls = manifest.get("Main") or manifest.get("main")
                stats["main_class"] = main_cls
                if main_cls and "." in main_cls:
                    parts = main_cls.split(".")
                    pkg_root = ".".join(parts[:2]) if len(parts) >= 3 else parts[0]
                    first_party_prefix = pkg_root.replace(".", "/") + "/"
                if not main_cls:
                    issues.append("manifest.json is missing 'Main' entrypoint field")
                else:
                    expected_entry = main_cls.replace(".", "/") + ".class"
                    if expected_entry not in names:
                        issues.append(f"Main entrypoint '{expected_entry}' not found in JAR")
            except Exception as exc:
                issues.append(f"Invalid JSON in manifest.json: {exc}")

        for name in names:
            if name.startswith("org/slf4j/") or name.startswith("META-INF/services/org.slf4j"):
                stats["slf4j_entries"] += 1
            if name.startswith("com/hypixel/"):
                stats["hypixel_entries"] += 1
            if name.startswith("org/sqlite/"):
                stats["sqlite_entries"] += 1
            elif "/sqlite/" in name and name.endswith(".class"):
                stats["relocated_sqlite_entries"] += 1

            is_first_party = (
                name.endswith(".class")
                and "/shaded/" not in name
                and (
                    name.startswith(first_party_prefix)
                    if first_party_prefix
                    else not name.startswith(("org/sqlite/", "META-INF/", "com/google/"))
                )
            )
            if is_first_party:
                data = zf.read(name)
                if len(data) >= 8:
                    magic, _minor, major = struct.unpack(">IHH", data[:8])
                    if magic == 0xCAFEBABE:
                        stats["first_party_classes"] += 1
                        if major == expected_major:
                            stats["java25_classes"] += 1
                        else:
                            issues.append(
                                f"Class '{name}' compiled with major={major} (expected Java 25 major={expected_major})"
                            )

    if stats["slf4j_entries"] > 0:
        issues.append(
            f"Found {stats['slf4j_entries']} org/slf4j entries — causes classloader collision with HytaleServer logger"
        )
    if stats["hypixel_entries"] > 0:
        issues.append(
            f"Found {stats['hypixel_entries']} shaded com/hypixel/** entries — Hytale Server JAR must be compileOnly"
        )
    if stats["relocated_sqlite_entries"] > 0 and stats["sqlite_entries"] == 0:
        issues.append(
            "Detected relocated sqlite classes without org/sqlite/ — breaks org.xerial sqlite-jdbc native JNI binding"
        )
    if stats["first_party_classes"] == 0:
        warnings.append("No first-party .class files detected in archive")

    return {
        "compliant": len(issues) == 0,
        "issues": issues,
        "warnings": warnings,
        "stats": stats,
    }


def audit_tebex_json(json_path: Path) -> Dict[str, Any]:
    issues: List[str] = []
    warnings: List[str] = []
    if not json_path.exists():
        return {"compliant": False, "issues": [f"File not found: {json_path}"], "warnings": []}

    try:
        payload = json.loads(json_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"compliant": False, "issues": [f"Invalid JSON: {exc}"], "warnings": []}

    packages = payload.get("packages", payload if isinstance(payload, list) else [payload])
    for idx, pkg in enumerate(packages):
        name = pkg.get("name", f"package_{idx}")
        cmds_on_buy = pkg.get("on_purchase", pkg.get("commands", []))
        cmds_on_refund = pkg.get("on_refund", [])
        cmds_on_chargeback = pkg.get("on_chargeback", [])

        if not cmds_on_buy:
            warnings.append(f"[{name}] No on_purchase commands defined")
        if not cmds_on_refund and not cmds_on_chargeback:
            warnings.append(
                f"[{name}] Missing on_refund / on_chargeback revocation commands (chargeback exposure)"
            )

        for cmd in list(cmds_on_buy) + list(cmds_on_refund) + list(cmds_on_chargeback):
            if not isinstance(cmd, str):
                continue
            if cmd.startswith("/"):
                warnings.append(f"[{name}] Console command '{cmd}' starts with leading '/'")
            for regex, reason in DANGEROUS_CMD_PATTERNS:
                if regex.search(cmd):
                    issues.append(f"[{name}] {reason}: '{cmd}'")

    return {"compliant": len(issues) == 0, "issues": issues, "warnings": warnings}


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="OrbisForge Hytale Java 25 JAR & Tebex Webhook Auditor"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_jar = sub.add_parser("audit-jar", help="Audit a Hytale Java 25 shaded plugin JAR")
    p_jar.add_argument("jar", type=Path)
    p_jar.add_argument("--expected-major", type=int, default=69)

    p_tbx = sub.add_parser("audit-tebex", help="Audit a Tebex package webhook JSON config")
    p_tbx.add_argument("config", type=Path)

    args = parser.parse_args(argv)
    if args.cmd == "audit-jar":
        res = audit_jar(args.jar, expected_major=args.expected_major)
    else:
        res = audit_tebex_json(args.config)

    print(json.dumps(res, indent=2))
    return 0 if res["compliant"] else 1


if __name__ == "__main__":
    sys.exit(main())
