import json
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import tebex_hytale_auditor as auditor  # noqa: E402


def make_dummy_class(major: int = 69) -> bytes:
    return struct.pack(">IHH", 0xCAFEBABE, 0, major) + b"\x00" * 16


class TestTebexHytaleAuditor(unittest.TestCase):
    def test_valid_java25_sqlite_jar_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            jar = Path(td) / "ValidPlugin.jar"
            with zipfile.ZipFile(jar, "w") as zf:
                zf.writestr(
                    "manifest.json",
                    json.dumps({"Group": "gg.orbisforge", "Name": "Starter", "Version": "1.0.0", "Main": "gg.orbisforge.StarterPlugin"}),
                )
                zf.writestr("gg/orbisforge/StarterPlugin.class", make_dummy_class(69))
                zf.writestr("org/sqlite/JDBC.class", make_dummy_class(52))
            res = auditor.audit_jar(jar)
            self.assertTrue(res["compliant"], res)
            self.assertEqual(res["stats"]["java25_classes"], 1)

    def test_slf4j_leak_and_wrong_bytecode_fail(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            jar = Path(td) / "BadPlugin.jar"
            with zipfile.ZipFile(jar, "w") as zf:
                zf.writestr(
                    "manifest.json",
                    json.dumps({"Name": "Bad", "Main": "gg.orbisforge.BadPlugin"}),
                )
                zf.writestr("gg/orbisforge/BadPlugin.class", make_dummy_class(65))  # Java 21
                zf.writestr("org/slf4j/Logger.class", make_dummy_class(52))
                zf.writestr("com/hypixel/hytale/Server.class", make_dummy_class(69))
            res = auditor.audit_jar(jar)
            self.assertFalse(res["compliant"])
            self.assertGreaterEqual(len(res["issues"]), 3)

    def test_relocated_sqlite_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            jar = Path(td) / "RelocatedSqlite.jar"
            with zipfile.ZipFile(jar, "w") as zf:
                zf.writestr(
                    "manifest.json",
                    json.dumps({"Name": "Reloc", "Main": "gg.orbisforge.RelocPlugin"}),
                )
                zf.writestr("gg/orbisforge/RelocPlugin.class", make_dummy_class(69))
                zf.writestr("gg/orbisforge/shaded/sqlite/JDBC.class", make_dummy_class(52))
            res = auditor.audit_jar(jar)
            self.assertFalse(res["compliant"])
            self.assertTrue(any("JNI" in i for i in res["issues"]))

    def test_tebex_command_injection_and_clean_config(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            clean_cfg = Path(td) / "clean.json"
            clean_cfg.write_text(
                json.dumps(
                    {
                        "packages": [
                            {
                                "name": "Season 1 VIP Pass",
                                "on_purchase": ["bp grantvip {username} season_1 {transaction}"],
                                "on_refund": ["bp revokevip {username} season_1 {transaction}"],
                                "on_chargeback": ["bp revokevip {username} season_1 {transaction}"],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            res_ok = auditor.audit_tebex_json(clean_cfg)
            self.assertTrue(res_ok["compliant"])
            self.assertEqual(res_ok["warnings"], [])

            bad_cfg = Path(td) / "bad.json"
            bad_cfg.write_text(
                json.dumps(
                    {
                        "packages": [
                            {
                                "name": "Unsafe Pack",
                                "on_purchase": ["bp grantvip {username}; op {username}"],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            res_bad = auditor.audit_tebex_json(bad_cfg)
            self.assertFalse(res_bad["compliant"])


if __name__ == "__main__":
    unittest.main()
