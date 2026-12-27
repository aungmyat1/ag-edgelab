# Terminal Configuration Record — VT Markets (Pty) MT5 Terminal

**Recorded:** 2026-12-27
**Purpose:** Preserve the terminal's EAs, indicators, profiles, and settings so
they are **not changed when switching account logins**. This is the canonical
reference for the research terminal.

---

## 1. Terminal Identity

| Field | Value |
|---|---|
| Data folder | `C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\9BB124B7D418C7FB69DF2865535BA9BF` |
| Install | `C:\Program Files\VT Markets (Pty) MT5 Terminal\terminal64.exe` |
| Broker | VT Markets (Pty) Ltd |
| Account | 1144985 (VTMarkets-Demo, USD, leverage 1:100, hedging) |
| Build | 6410 (12 Dec 2026) |
| Server timezone | GMT+6 (broker server) |
| Strategy timezone | MMT (UTC+6:30) for session windows |

## 2. Account-Login Invariant Rule

**When changing account login (demo/live), the following MUST NOT change:**

- `MQL5\Experts\*.ex5` — all compiled EAs (see §4)
- `MQL5\Indicators\*.ex5` — all compiled indicators (see §5)
- `MQL5\Scripts\*.ex5` — all compiled scripts
- `MQL5\Presets\*.set` — all input presets (see §6)
- `MQL5\Profiles\*` — chart profiles, templates, symbol sets (see §7)
- `MQL5\Files\*` — data files, logs, exports
- `config\terminal.ini`, `config\common.ini` — terminal settings
- `config\hotkeys.ini`, `config\services.ini` — UI/services config

**What DOES change per login (expected, do not treat as config loss):**
- `config\accounts.dat` — account credentials/session
- `config\servers.dat` — server list (may add/remove broker servers)
- `bases\*` — broker-specific market data caches
- `MQL5\Files\*` runtime artifacts tied to a specific account

## 3. Key Config Files

| File | Purpose |
|---|---|
| `config\terminal.ini` | Window layout, chart bar state, attached EAs/indicators per chart |
| `config\common.ini` | Terminal-wide settings |
| `config\accounts.dat` | Account list (login-specific) |
| `config\agents.dat` | Tester agent config (ports 3000-3011) |
| `config\servers.dat` | Broker server list |
| `config\hotkeys.ini` | Custom hotkeys |
| `config\services.ini` | Terminal services (P1144985_DataSheet, P1144985_MarketMapExport) |

## 4. Compiled EAs (MQL5\Experts) — 50 files

Key research EAs (full list in `MQL5\Experts\`):

| EA | Purpose |
|---|---|
| `ST_SilverBullet_SweepFVG_v1.ex5` | Silver Bullet sweep+FVG v1.0.0 (frozen baseline) |
| `ST_SilverBullet_SweepFVG_v1_1_0.ex5` | v1.1.0 child (M15 ATR SL floor, CE50, TTL90) |
| `ST_SilverBullet_SweepFVG_v1_1_0_A_SL.ex5` | Ablation A (far edge, TTL45) |
| `ST_SilverBullet_SweepFVG_v1_1_0_B_MID.ex5` | Ablation B (CE50, TTL45) |
| `ST_SilverBullet_SweepFVG_v1_1_0_TEST.ex5` | v1.1.0 tester build (auto-confirm) |
| `ST_SilverBullet_SweepFVG_v1_TEST.ex5` | v1.0.0 tester build (auto-confirm) |
| `P1144985_SweepRetest.ex5` | Sweep-retest EA (H1/M5 variant) |
| `P1144985_ChatExec_v021.ex5` | Chat execution EA |
| `P1144985_ManualManager_*.ex5` | Manual trade manager family (v110-v160) |
| `PivotEmaRsiScalper*.ex5` | Pivot/EMA/RSI scalper family (v140-v148) |
| `NY4H_ReturnToRange_*.ex5` | NY 4H range return family |
| `ST_XAU_EMA20_50_RSI7_V1.ex5` | XAU EMA/RSI strategy |
| `Scalp_AutoEntry_100USD_EA.ex5` | Auto-entry scalper |
| `SystematicLimitScalper.ex5` | Systematic limit scalper |

## 5. Compiled Indicators (MQL5\Indicators) — 30 files

Key indicators: `AG_SessionLevels`, `BTCUSD_Manual_Scalp_Toolkit`,
`BTCUSD_Scalp_Bias_M15`, `BTC_Scalp_Readiness_Scanner_v1_20`,
`EmaRibbon21_55_100`, `Independent_SMC_Structure_Liquidity`,
`Multi_Timeframe_Trend_Matrix_MT5`, `NY4H_M5_RangeSetupMonitor`,
`NY4H_M5_RangeVisual`, `NY_4H_Reference_Strict`, `OR4H_M5_Entry_Watch_Indicator`,
`PillarScalper_LiquidityMap`, `PillarScalper_Signals`, `Pivot_Points_Scalp_Pro`,
`Scalp_1R_Room_Check`, `Scalp_MultiSymbol_Scanner`, `Session_VWAP`,
`ST_Crypto_Session_Matrix_V2`, `SuperScalp_Pro_Mode1_Signals`, `swing_line`,
`Video_4H_Range_Watch_Entry`.

## 6. Presets (MQL5\Presets) — 70+ .set files

Includes: `sb_fvg_dev_01.set`, `ST0_*`, `ST1_*`, `ST2_*`, `ST3_*`,
`P1144985_ManualManager_*`, `PillarScalper_*`, `LSMC_BTCUSD_M5_*`,
`BTCUSD_Scalp_*`, `D0_XAU_*`, `SessionSweepMSS_BTCUSD_M5_Live.set`,
`Independent_SMC_BTCUSD_M15.set`, `MANIFEST.sha256`.

## 7. Profiles (MQL5\Profiles)

| Subfolder | Contents |
|---|---|
| `Charts` | 5 chart profiles |
| `Tester` | 12+ tester profiles (NY4H_V102_PRE_DIAGNOSTIC, OR4H_COMPARE, P1488-P1492, R1Y2, 4H5M_ReturnRange, etc.) |
| `Templates` | Chart templates |
| `SymbolSets` | Symbol watchlists |
| `Agents` | Tester agent profiles |
| `Community` | Community profiles |

## 8. Tester Configuration

- **Agents:** local agents on ports 127.0.0.1:3000–3011
  (`Tester\Agent-127.0.0.1-3000` etc.)
- **Tester data:** `C:\Users\aungp\AppData\Roaming\MetaQuotes\Tester\9BB124B7D418C7FB69DF2865535BA9BF`
- **Model=4** (every-tick real) for research backtests
- **Headless runs:** `terminal64.exe /config:<ini>` with `ShutdownTerminal=1`
- **Known constraint:** tester agents do NOT sync `MQL5\Presets\` — use
  dedicated TEST binaries with hardcoded inputs for headless runs.

## 9. Services

| Service | Purpose |
|---|---|
| `P1144985_DataSheet` | Data sheet export |
| `P1144985_MarketMapExport` | Market map export |

## 10. Verification Checklist (after any account login change)

- [ ] `MQL5\Experts\*.ex5` unchanged (compare hashes if needed)
- [ ] `MQL5\Indicators\*.ex5` unchanged
- [ ] `MQL5\Presets\*.set` unchanged
- [ ] `MQL5\Profiles\*` unchanged
- [ ] `config\terminal.ini` unchanged (chart/EA attachments preserved)
- [ ] Only `accounts.dat`, `servers.dat`, `bases\*` changed (expected)

---

## 11. Live Terminal (VT Markets MT5 Live)

**Data folder:** `C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\AB68C0F94E5D36DCE8B3EA4E0FB9CA19`
**Install:** `C:\Program Files\VT Markets MT5 Live\terminal64.exe`
**Bases:** VTMarkets-Demo, VTMarkets-Live, VTMarkets-Live 5, VTMarkets-Live 9

### Live EAs (4)
| EA | Purpose |
|---|---|
| `P1144985_ManualManager_CashTrailing_v130_RatioTP.ex5` | Manual manager v130 |
| `P29353600_ManualManager_CashTrailing_v120_LIVE.ex5` | Live cash trailing v120 |
| `P29353600_ManualManager_v170_LiveReadiness.ex5` | Live readiness v170 |
| `pillarscalper_manual_trade_manager.ex5` | Pillar scalper manual manager |

### Live Indicators (3)
`Multi_Timeframe_Trend_Matrix_MT5`, `ST_Crypto_Session_Matrix_V2`,
`Video_4H_Range_Watch_Entry`

### Live Scripts (2)
`SampleOrder`, `SampleOrderBTC`

### Live Presets (12)
`BTC_M15_Multi_Timeframe_Trend_Matrix`, `LSMC_BTCUSD_M5_Live`,
`P29353600_ManualManager_CashTrailing_v120_5SL_10TP_LIVE`,
`P29353600_ManualManager_v170_LiveReadiness_DISABLED`,
`P29353600_ManualManager_v1_02_LIVE_Gap5`, `pillarscalper_config_preset`,
`PillarScalper_LiquidityMap_V2_BTCUSD`, `ST0_BTCUSD_D1_DEV`,
`ST_Crypto_Session_Matrix_V2_BTCUSD_M15`, etc.

### Live manifest
`terminal_artifacts_manifest_LIVE.sha256` (21 files, `LIVE\` prefix) — verify
with `verify_terminal_artifacts.ps1` after any login change.

### Live account-login invariant
Same rule as §2: EAs, indicators, scripts, presets, profiles, and
`config\terminal.ini` must NOT change when switching logins. Only
`accounts.dat`, `servers.dat`, and `bases\*` are expected to change.
