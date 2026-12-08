# Hytale Java 25 SQLite WAL & Tebex Plugin Starter (+ Bytecode/Classloader Auditor CLI)

<p align="center">
  <a href="https://github.com/gusikows5/hytale-java25-sqlite-starter/actions/workflows/ci.yml"><img src="https://github.com/gusikows5/hytale-java25-sqlite-starter/actions/workflows/ci.yml/badge.svg" alt="CI Status" /></a>
  <img src="https://img.shields.io/badge/Hytale%20Server-Java%2025%20(class%20v69.0)-F59E0B" alt="Java 25 class v69.0" />
  <img src="https://img.shields.io/badge/SQLite-WAL%20Anti--Dupe%20%7C%20Zero%20SLF4J%20Leak-10B981" alt="SQLite WAL" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-38BDF8" alt="MIT License" /></a>
</p>

A production-tested **Gradle 9.2 + OpenJDK 25 (`class v69.0`)** Hytale server plugin reference blueprint and **zero-dependency Python 3 bytecode/Tebex security auditor CLI** built by [**OrbisForge Studio**](https://gusikows5.github.io/orbisforge/).

---

## The 3 Hytale Java 25 Server Traps This Solves

1. **`org.slf4j` Classloader Startup Crashes**: Shading `org.xerial:sqlite-jdbc` with default `shadowJar` settings pulls `org/slf4j/**` into your plugin JAR, colliding with `HytaleServer.jar`'s internal logger.
2. **Broken Native SQLite `.so` / `.dll` JNI Loading**: Blindly relocating `org.sqlite` breaks native C/JNI method bindings at runtime on Linux and Windows dedicated hosts.
3. **5-Minute World Crash-Rollback Reward Dupes**: Storing economy claims or Tebex unlocks in flat JSON/YAML inside world-synced folders allows players to re-claim rewards whenever a Hytale world thread crashes and rolls chunks back.

---

## Included Tools & Reference Blueprint

- `build.gradle.kts` — Ready-to-copy **Gradle 9 + Java 25 toolchain** configuration against `com.hypixel.hytale:Server:0.7.7` (`compileOnly`), keeping `org.sqlite` unrelocated while stripping `org/slf4j/**` and relocating Gson.
- `src/main/java/gg/orbisforge/starter/SqliteWalPluginTemplate.java` — Minimal Hytale `JavaPlugin` initializing an external `PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;` anti-dupe claim ledger + strict `^[A-Za-z0-9_]{2,24}$` Tebex username sanitizer.
- `tools/tebex_hytale_auditor.py` — **Zero-dependency Python 3 CLI** that inspects any compiled Hytale `.jar` and Tebex package JSON before deployment:

```bash
# 1. Verify a shaded Hytale plugin JAR (Java 25 v69.0, 0 org.slf4j leaks, unrelocated org.sqlite, 0 shaded com.hypixel)
python3 tools/tebex_hytale_auditor.py audit-jar build/libs/MyHytalePlugin-1.0.0.jar

# 2. Audit Tebex webhook JSON templates for command injection & missing chargeback revocations
python3 tools/tebex_hytale_auditor.py audit-tebex tebex_packages.json
```

---

## Want the Complete Production Stack Ready in 5 Minutes?

Skip weeks of building UI pages, quest pools, shop economies, and webstores from scratch. Every pattern in this starter powers the [**OrbisForge Commercial Hytale Stack**](https://gusikows5.github.io/orbisforge/):

| Release | Description | Direct License & Preview |
| :--- | :--- | :--- |
| **OrbisBattlePass v1.0.0** (`$15.99`) | Full 50-tier Dual-Track (`Free` + `Tebex VIP`) Java 25 BattlePass, 36 rotating Daily/Weekly Hytale quests, Native `.ui` page + chat fallback, and offline Tebex queue. | [**Preview & Instant License →**](https://gusikows5.github.io/orbisforge/#buy-battlepass_1599) |
| **Skyblock & Lifesteal Setup v1.0.0** (`$19.99`) | Turnkey 3-world Hytale Java 25 server setup, 7-tier permissions, exploit-audited shop economy & Pre-Flight AOT safety harness. | [**Preview & Instant License →**](https://gusikows5.github.io/orbisforge/#buy-skyblock_1999) |
| **OrbisStore Tebex Theme v1.0.0** (`$24.99`) | Zero-VPS static Headless SPA (`$0/mo` on Cloudflare Pages, saves `£12.50/mo` Tebex Plus fee) + 17-file Hosted Twig theme. | [**Preview & Instant License →**](https://gusikows5.github.io/orbisforge/#buy-orbisstore_2499) |
| **Complete Commercial Bundle** (**`$49.99`** — *Save `$10.98`*) | All 3 production releases above pre-wired 1:1 with a 5-Minute Integration Guide. | [**Get Full Stack Bundle →**](https://gusikows5.github.io/orbisforge/#buy-bundle_4999) |

Also check out our free server diagnostics CLI: [**Hytale Pre-Flight & Safe-Update Checker**](https://github.com/gusikows5/hytale-preflight-checker).
