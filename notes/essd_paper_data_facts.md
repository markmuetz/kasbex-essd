# KASBEX ESSD paper: facts from the JASMIN data

Collected on 2026-10-15 from the files on JASMIN, to fill in the TODOs in the paper draft, and updated on 2026-11-20
(Kepler frequency, empty CAMRa scans, PPIs, and 5c–5e using the KASBEX IOP operations log) and on 2026-12-01 (Kepler
raw north angle and frequency evidence; corrected Kepler L1 v1.0.1, see `notes/ceda_archiving/README.md`). Everything here was read
from the data, unless it is attributed to the IOP log. Where a check did not confirm a statement in the draft, this
says so.

IOPs: one per case day. **IOP01 = 20250819, IOP02 = 20250827, IOP03 = 20250902, IOP04 = 20250909, IOP05 = 20250911.**

Sources:
- Data: `/gws/ssde/j25a/ncas_radar/vol2/cjw/projects/kasbex/` (written by Chris Walden).
- Derived products: `config.OUTDIR` = `/gws/ssde/j25b/parachute/mmuetz/data/kasbex/essd/v0.1`, made by this
  repo at commit `0f7b9d3` (scan CSVs, `camra_kepler_matches.csv`).
- Metadata and field values were read from every L1 file of the five IOPs (4,094 files), using
  `scripts/collect_l1_metadata.py` and `scripts/essd_paper_facts.py` (see "How this was made").

Status of each item:

| # | Item | Status |
|---|---|---|
| 1 | What will be archived | Done, apart from Kepler raw (not on this GWS) |
| 2 | Table 1 values | Done; Kepler beamwidth and calibration are not in the files |
| 3 | Counts | Done |
| 4 | Matching statistics | Done |
| 5 | Known problems | 4 confirmed and explained (b–e), 1 not confirmed (a); see 5 |
| 6 | Code provenance | Done |

---

## 1. What will be archived

### Directory layout

```
kasbex/
├── camra/
│   ├── raw/<YYYYMMDD>/radar-camra_<YYYYMMDDhhmmss>_{rhi,ppi,fix,s-p}-raw.nc   Chilbolton raw netCDF
│   │   ├── <day>/BAD_DATA/   (20250731, 20250801, 20250819; mostly ~20 kB stub files)
│   │   └── BAD_SCANS/        (3 RHIs from 20250819, 11:18-11:27)
│   └── L1/<YYYYMMDD>/ncas-radar-camra-1_cao_<YYYYMMDD-hhmmss>_{rhi,ppi,fix}_l1_v1.0.1.nc
│       ├── <day>/camra_noise_<day>.csv, camra_noise_<day>_calculated.csv   noise per scan
│       └── quicklooks/{ppi,rhi}/<day>/*.png   (rhi/20250909 and rhi/20250911 are not readable by mmuetz)
├── kepler/
│   └── L1/<YYYYMMDD>/ncas-mobile-ka-band-radar-1_cao_<YYYYMMDD-hhmmss>_{rhi,ppi}_l1_v1.0.0.nc
└── kasbex-command/kepler-2025071{4,5}-*.log   108 Kepler scan-command logs from tests on 14-15 July 2025
```

### Data levels

| Level | CAMRa | Kepler |
|---|---|---|
| Raw | Chilbolton raw netCDF (`*-raw.nc`): moments with calibration offsets already applied, not CfRadial | **Not on this GWS.** METEK native files must be somewhere else; ask Chris |
| L1 moments | CfRadial-1.4 / NCAS-Radar-1.0 netCDF4, one sweep per file, v1.0.1, QC flag fields included | CfRadial-1.4 / NCAS-Radar-1.0 netCDF4, one sweep per file, v1.0.0, no QC flags |
| Dealiased | **Does not exist** | **Does not exist** |
| Matched pairs | `camra_kepler_matches.csv` + README (this repo, 934 pairs, 109 kB) | (same file) |
| Quicklooks | PPI and RHI PNGs | none |

There is **no EDR (eddy dissipation rate) field** at any level.

### Files and sizes for the five IOPs (L1, apparent size)

| IOP | CAMRa RHI | CAMRa PPI | Kepler RHI | Kepler PPI |
|---|---|---|---|---|
| IOP01 (0819) | 590, 3.88 GB | 1, 0.19 GB | 50, 0.13 GB | 1, 1 MB |
| IOP02 (0827) | 190, 1.76 GB | 1, 0.21 GB | 276, 0.83 GB | – |
| IOP03 (0902) | 459, 3.54 GB | – | 529, 1.30 GB | – |
| IOP04 (0909) | 422, 2.62 GB | 121, 0.21 GB | 119, 0.29 GB | – |
| IOP05 (0911) | 609, 3.99 GB | 162, 0.25 GB | 564, 1.00 GB | – |
| **Total** | **2,270, 15.8 GB** | **285, 0.86 GB** | **1,538, 3.55 GB** | **1, 1 MB** |

So the L1 for the five IOPs comes to about **20.2 GB** in 4,094 files. Typical file sizes: CAMRa RHI about 7 MB,
Kepler RHI about 2.3 MB.

The CAMRa L1 directories also hold pre-campaign and test days: 20250731 (33 files, 0.3 GB), 20250801 (54, 0.9 GB)
and 20250807 (3 PPIs). There are also 2 `fix` files on 20250731.

CAMRa raw for the IOPs (scan type, count, size):

| Day | RHI | PPI |
|---|---|---|
| 20250819 | 652, 4.97 GB | 1, 0.22 GB |
| 20250827 | 196, 2.51 GB | 1, 0.21 GB |
| 20250902 | 510, 5.00 GB | – |
| 20250909 | 301, 2.30 GB | 75, 0.17 GB |
| 20250911 | **none on this GWS** | **none** |

The raw directories also have days with no L1: 20250815, 20250818 and 20250829. The raw RHI counts do not match the
L1 counts. For example, 20250909 has 301 raw RHIs but 422 L1 RHIs, so the raw copy here is incomplete. Before
archiving raw, ask Chris where the complete set is.

### File naming

- CAMRa L1: `ncas-radar-camra-1_cao_<YYYYMMDD-hhmmss>_<scan>_l1_v1.0.1.nc`
- Kepler L1: `ncas-mobile-ka-band-radar-1_cao_<YYYYMMDD-hhmmss>_<scan>_l1_v1.0.0.nc`
- The timestamp is the start of the scan (UTC).

### Variables (from `ncdump -h`; the full headers are in the appendix)

**CAMRa L1** (dims `time` = rays, `range` = 2663):
`DBZ_H` (dBZ), `VEL_H`, `VEL_V`, `VEL_HV` (m s-1), `ZDR` (dB), `LDR` (dB), `SPW_HV` (m s-1), `PHIDP` (degree),
`CXC` (unitless), `DDV` (unitless; differential Doppler velocity), `PHI_HV`, `PHI_HVD` (degree), `SNR_H`, `SNR_V`,
`SNR_X` (dB).
QC flag fields (byte, flags add together): `QC_DBZ_H`, `QC_ZDR`, `QC_LDR`, `QC_VEL_HV`, `QC_CXC`, `QC_PHIDP`,
`QC_SPW_HV`. The flag values are 0 good, 1 low SNR H, 2 low SNR V, 4 low correlation, 8 high spectrum width and
16 low SNR X. In a typical file only about 4% of gates have `QC_DBZ_H == 0` (median over files), because most gates
are noise.

**Kepler L1** (dims `time` = rays, `range` = 637):
`DBZ` (dBZ), `VEL` (m s-1), `WIDTH` (m s-1), `LDR` (dB), `SNR` (dB), `RHOHX` (unitless), `PHIHX` (degrees). There are
also the per-ray variables `scan_rate`, `antenna_transition` and `radar_measured_transmit_power_h` (no units
attribute; values of about 44.6), the per-sweep variable `target_scan_rate`, and `azimuth_correction`. There are
no QC flag fields.

Global attributes, both radars: `Conventions = "NCAS-Radar-1.0 CfRadial-1.4 instrument_parameters radar_parameters
geometry_correction"`, `licence` = OGL-UK-3.0, `creator_name` = Chris Walden, `project` = KASBEX, PI = Mark
Muetzelfeldt, `processing_software_url/version`, `instrument_software(_version)`, `history`. The Kepler files lack
several attributes that the standard requires (see `notes/ceda_archiving/README.md`).

---

## 2. Values for Table 1 (from file metadata)

The values are the same in every file unless the table says otherwise.

| Parameter | CAMRa | Kepler |
|---|---|---|
| Frequency | 3.0765 GHz (raw `frequency`) | **35.15 GHz** (raw wavelength 8.529 mm). The L1 `frequency` variable says 35.5 GHz, but that is a default (see below) |
| Gate spacing | 74.948 m | 59.960 m |
| Number of gates | 2663 | 637 |
| First gate centre | −526.7 m (negative; the first ~7 gates are before the antenna) | 239.8 m |
| Last gate centre (max range) | 198.985 km | 38.374 km |
| PRT / PRF | 1.634 ms / **612 Hz** | 0.30303 ms / **3300 Hz** |
| Pulse width | 0.5 µs (L1 `pulse_width` = 500 with units "seconds", a metadata error; raw `pulse_period` = 500 µs) | 0.4 µs |
| Pulses per ray | **256** (128 pulse pairs) in IOP02–05; **128** (64 pairs) in IOP01 and in 10 IOP05 scans (raw `pulses_per_ray`, `-pulse_pairs` in `history`) | **256** at 0.5° s⁻¹ (IOP03–05); **128** at 2° s⁻¹ (IOP01–02) (ray interval / PRT). Exceptions: 65 IOP03 scans at 128, 2 IOP01 scans at 256 |
| Ray interval | 0.42 s (0.22 s in IOP01) | 0.078 s (0.039 s in IOP01–02) |
| Nyquist velocity | **±7.45 m s⁻¹** for `VEL_H`, `VEL_V`; **±14.91 m s⁻¹** for `VEL_HV` (`field_limit_upper`, raw `folding_velocity`) | **±7.04 m s⁻¹** (`VEL:field_limit_upper`) |
| Beamwidth | 0.28° H and V; 25 m antenna | **not in the files** (needs the METEK spec) |
| Elevation scan rate | **0.50° s⁻¹** (measured median 0.499; command `-sv 0.5`; 4 scans at 1.0) | **IOP01–02: ≈2° s⁻¹** (measured 2.04; `target_scan_rate` ±1.96–1.98). **IOP03–05: 0.5° s⁻¹** (measured 0.514; `target_scan_rate` ±0.5) |
| Peak transmit power | 560 kW (raw `transmit_power`) | `radar_measured_transmit_power_h` median 44.7, units not given (probably dBm or W) |
| Antenna altitude | 100 m (`altitude`); 16 m above ground; ground 84 m above the EGM2008 geoid | 87 m |
| Position | 51.14499 N, 1.43841 W (L1 longitude is stored as 358.562) | 51.1447 N, 1.43935 W |

**7.0 vs 13.3 m s⁻¹:** Kepler's Nyquist velocity is 7.04 m s⁻¹ in every file (`VEL:field_limit_upper` =
7.03656). It equals λ·PRF/4 with λ = 8.529 mm (35.15 GHz): 8.529 mm × 3300 Hz / 4 = 7.04 m s⁻¹. No velocity limit
of 13.3 m s⁻¹ appears anywhere, for either radar. CAMRa's limits are 7.45 (single polarisation) and 14.91 (H+V
combined).

**Kepler frequency, 35.1 vs 35.5 GHz:** the draft's 35.1 GHz (more precisely 35.15 GHz) is right. The L1 value of
35.5 GHz is a nominal default. The evidence:

- Every KASBEX Kepler L1 file has `frequency` = 3.55e10 exactly (λ = 8.445 mm). There is no wavelength variable.
  The published CCREST-M Kepler v1.0.1 files on CEDA (kepler-radar-utils v1.1.0) also have exactly 3.55e10.
- The only Kepler raw (METEK mmclx) on the GWS is from COBALT
  (`/gws/ssde/j25a/ncas_radar/vol2/cjw/projects/cobalt/mom/20241210/20241210_144707.mmclx.gz`, `system` = B3XC23,
  the same radar). It has `lambda` = 0.00852916 m, which is 35.149 GHz. Its `LO_Frequency` is 0, so it is unusable.
- kepler-radar-utils computes the velocity limit from the raw wavelength (v1.0.0 `kepler_utils.py` l.531:
  `vfold = prf * lambda / 4`). Working back from `field_limit_upper` gives λ = 8.5292 mm, i.e. 35.149 GHz, for both
  KASBEX (7.0366 m s⁻¹ at 3300 Hz) and CCREST-M (10.6615 m s⁻¹ at 5000 Hz). With 35.5 GHz the limits would be
  6.97 and 10.56.
- The code is meant to set `frequency` = c / `lambda` from the raw (v1.0.0 l.1030–1040, v1.1.0 l.1384–1392), which
  would give 35.15 GHz. v1.1.0 hard-codes `freq_var[:] = [35.5e9]` when frequency is missing (l.2552). v1.0.0 has
  no 35.5 anywhere, so the KASBEX v1.0.0 value comes from code that is not in that release.
- **A raw/L1 pair (2026-12-01).** The published COBALT Kepler L1 on CEDA
  (`/badc/ncas-cao/data/ncas-mobile-ka-band-radar-1/20241210_cobalt/v1.0.3/level1/v1.0.3/20250119/ncas-mobile-ka-band-radar-1_cao_20250119-000530_vpt_l1_v1.0.3.nc`,
  kepler-radar-utils v1.1.0) also says 3.55e10, with `VEL:field_limit_upper` = 7.4630160 and `prt` = 0.00028571 s.
  Its raw file (`cobalt/mom/20250119/20250119_000529.vert.mmclx.gz`) has `lambda` = 8.52916 mm, `prf` = 3500 Hz and
  the METEK software's own `NyquistVelocity` = 7.4630156 m s⁻¹, defined in the file as "Speed of Light * Pulse
  Repetition Frequency / (4 * Frequency)". That value requires 35.149 GHz (35.5 GHz would give 7.389). So the radar's
  own software uses 35.149 GHz, and the L1 frequency contradicts the Nyquist velocity stored next to it.
- The raw `lambda` is 8.529161 mm in every raw file sampled from 10 Dec 2024 to 26 Nov 2025, which brackets KASBEX.
- METEK gives the MIRA-35 standard frequency as 35.1 GHz ± 100 MHz (https://guest.metek.de/mira36x.html), and STFC's
  Kepler page says typically 35.1 GHz, wavelength 8.55 mm
  (https://www.chilbolton.stfc.ac.uk/Pages/Kepler-radar.aspx). METEK says the older MIRA-36 ran at 35.5 GHz, the
  likely origin of the default.
- No KASBEX document, the draft or Mark's personal email gives a source for either value (searched 2026-12-01).

**Corrected** in the Kepler L1 v1.0.1 files (`kasbex_essd.kepler_fix`): `frequency` = c / 8.529161 mm = 35.149 GHz.
The published CCREST-M and COBALT Kepler data on CEDA have the same error; worth telling CEDA and Chris.

**2 vs 0.5° s⁻¹ for Kepler:** both values are correct, for different IOPs. Kepler scanned at about 2° s⁻¹ in
IOP01–02 and at 0.5° s⁻¹ in IOP03–05. The measured rate (d elevation / d time) is 2–3% above the target rate.
At the fast rate, the `scan_rate` variable reads 1.0, half the measured rate. The 60 bad-pointing scans in IOP04
have `target_scan_rate = -1000`.

**Elevation range of the RHIs** (median of the highest elevation, with min–max): CAMRa 7–16° (up to 45°); Kepler
25° in IOP01–02, 12–25° in IOP03–05 (up to 45°).

### Calibration, noise and SNR thresholds

- **CAMRa** (raw global and variable attributes, the same on IOP01–04; there is no raw for IOP05): `ZED_H:applied_calibration_offset =
  7.3` dB, `ZDR:applied_calibration_offset = 0.62` dB, `radar_constant = 64.7`, `receiver_gain = 45.5` (dB),
  `cable_losses = 4.8` (dB), `extra_attenuation = 0`, 12-bit ADC. The L1 files carry none of these numbers.
- **CAMRa noise:** `camra_noise_<day>.csv` gives the noise per scan (`noiseh`, `noisev`, `noisex` and their standard
  deviations, units not stated). The medians are very stable: H −36.4, V −36.4, X −39.5 (the 5–95% range of H is
  under 0.2). The `*_calculated.csv` files are empty (`--`) except on 20250902.
- **CAMRa SNR threshold:** the moments are **not** masked by SNR (`DBZ_H` stays valid down to an SNR of −60 dB in a
  typical file, as the median over files). Low-SNR gates are flagged in the `QC_*` fields instead. The SNR threshold used for the flags is
  not stored in the files.
- **Kepler:** the files carry no calibration constants or noise levels. The moments **are** masked by SNR: the lowest
  SNR where `DBZ` is valid is −14.9 to −13.5 dB (5th–95th percentile over files, median −14.2 dB). So the
  effective threshold is about **−15 dB**. The threshold itself is not stored. The `azimuth_correction` variable is
  55.9° in every file, but `history` says `revised_northangle` = 55.5° (IOP01–03) or 55.62° (IOP04–05); see 5b.

---

## 3. Counts for the abstract and the IOP table

**Note (2026-12-01):** sections 3 and 4 use the v0.1 outputs (all IOPs, Kepler v1.0.0). The v0.2 outputs (IOP03 and
IOP05 only, Kepler v1.0.1 with IOP03 azimuths +0.12°) have **892 matched pairs: IOP03 348, IOP05 544**. The IOP03
count drops by 5 because the corrected azimuths move a few pairs across the 0.2° window. Lag medians: IOP03 30 s,
IOP05 21 s, both 24 s. Δaz medians: IOP03 −0.001°, IOP05 −0.002°; all pairs but one within ±0.016°.

RHI scans per IOP with first and last start times (UTC). The last scan's end time is in brackets.

| IOP | Date | CAMRa RHIs | CAMRa first – last | Kepler RHIs | Kepler first – last | Matched pairs |
|---|---|---|---|---|---|---|
| IOP01 | 2025-08-19 | 590 | 08:32:10 – 15:59:14 (15:59:38) | 50 | 07:55:49 – 15:16:54 (15:17:11) | 0 |
| IOP02 | 2025-08-27 | 190 | 09:10:24 – 14:49:06 (14:49:56) | 276 | 09:34:54 – 15:33:21 (15:33:38) | 1 |
| IOP03 | 2025-09-02 | 459 | 09:23:39 – 16:26:28 (16:27:08) | 529 | 07:30:37 – 16:06:28 (16:07:21) | 353 |
| IOP04 | 2025-09-09 | 422 | 08:49:41 – 15:57:15 (15:58:26) | 119 (59 usable) | 06:57:29 – 11:27:32 (11:28:28); usable from 10:19:46 | 36 |
| IOP05 | 2025-09-11 | 609 | 07:36:22 – 16:04:20 (16:04:36) | 564 | 07:03:47 – 16:04:56 (16:06:30) | 544 |
| **Total** | | **2,270** | | **1,538** (1,478 usable) | | **934** |

- Kepler IOP04: the first 60 RHIs (06:57–09:45) have broken pointing data and are left out of the matching.
- PPIs (not counted above): CAMRa 1 / 1 / 0 / 121 / 162 in IOP01–05; Kepler 1, in IOP01. Apart from one full PPI
  per day, the CAMRa PPIs are dummy PPIs: 120 in IOP04 (from 08:20:35) and 161 in IOP05. Each dummy PPI has a median
  of 5 rays, is 0.85° wide and lasts 1.7 s. The single full PPIs are: IOP01 360° at 08:16:58 (el 1°); IOP02 a 199°
  sector at 09:15:10 (el 1°); IOP04 360°; IOP05 360°. According to the IOP log, the dummy PPIs were first issued on
  9 Sep at 09:05Z and made 1° wide at 09:32Z.
- Time span of the matched pairs (CAMRa scan start): IOP02 14:47:16 only; IOP03 09:38:10 – 16:06:22; IOP04 10:20:02
  – 11:27:12; IOP05 08:18:14 – 16:04:20.
- Gaps of more than 10 minutes in each radar's scanning: CAMRa IOP01 09:45–09:58, IOP02 09:12–09:32, IOP04
  10:54–11:05, IOP05 07:44–08:18. Kepler IOP01 has almost no data between 07:56 and 14:52 (only one scan at 08:55).
  Kepler IOP02 has eight gaps of 12–21 minutes. Kepler IOP03 has a gap at 07:50–08:36. Kepler IOP05 has gaps at
  07:08–07:22, 07:24–07:39 and 07:43–08:18.

---

## 4. Scan-matching statistics

Matching rule (from `camra_kepler_matches_README.txt`): a Kepler scan matches a CAMRa scan if it starts 0–60 s
after the CAMRa scan starts, and their mean azimuths differ by less than 0.2°.

**Δt (Kepler start − CAMRa start)**, in seconds:

| | n | min | p10 | p25 | median | mean | p75 | p90 | max |
|---|---|---|---|---|---|---|---|---|---|
| All | 934 | 1 | 11 | 17 | **24** | 24.1 | 31 | 37 | 48 |
| IOP02 | 1 | 11 | | | 11 | | | | 11 |
| IOP03 | 353 | 1 | 18 | 23 | **29** | 29.3 | 36 | 41 | 48 |
| IOP04 | 36 | 1 | 12 | 18 | **23** | 23.7 | 29 | 34.5 | 48 |
| IOP05 | 544 | 1 | 9 | 15 | **21** | 20.8 | 27 | 32.7 | 47 |

Histogram, 5 s bins from 0 to 60 s: `22, 53, 87, 144, 177, 177, 117, 99, 48, 10, 0, 0`. No pair is more than 48 s
apart, so the 60 s window is not what limits the matches. The paper figure is `camra_kepler_time_lag_hist.pdf`.

The median lag measured at scan mid-points is 26 s, and at scan ends 28 s (IOP03: 31.5 and 33 s). Median scan
duration of matched pairs: CAMRa 30 s, Kepler 33.5 s.

**Δazimuth (Kepler − CAMRa)**, in degrees:

| | median | p10 | p90 | min | max |
|---|---|---|---|---|---|
| All | −0.005 | −0.124 | +0.003 | −0.130 | +0.177 |
| IOP02 | −0.117 (1 pair) | | | | |
| IOP03 | **−0.121** | −0.125 | −0.116 | −0.130 | +0.177 |
| IOP04 | **−0.002** | −0.005 | +0.005 | −0.009 | +0.008 |
| IOP05 | **−0.002** | −0.007 | +0.004 | −0.015 | +0.009 |

The distribution has two clusters: IOP02–03 at about −0.12°, and IOP04–05 at about 0°. Six pairs lie between
+0.10 and +0.18°. The 0.2° window does not clip the distribution. With the azimuth window widened to 2°, the
clusters stay at the same places and the extra candidates spread out to ±2° (these are scans aimed at different
targets, not matches).

**Multiple candidates:** **none.** Every CAMRa scan has either 0 or 1 Kepler candidate (1,336 with none, 934 with
one). The "pick the first candidate" branch of `find_matches` never runs, and no Kepler scan is matched twice.

**CAMRa scans without a match:** IOP01 590 of 590, IOP02 189 of 190, IOP03 106 of 459, IOP04 386 of 422, IOP05 65 of
609.

---

## 5. Checks of the known problems

### a) Kepler lag of 35–40 s: not confirmed

The median start-time lag is **24 s** overall and **29 s** in IOP03, the largest of any IOP. Only 12% of pairs have
a lag of 35–40 s (15% if measured at scan ends). Lags above 35 s are common only in IOP03: p75 = 36 s,
p90 = 41 s. If the draft's 35–40 s figure came from IOP03, or from an early version of the matching, it needs
updating.

### b) Kepler azimuth offset of about 0.12°: confirmed for IOP02–03 only, and the cause is known

The offset is −0.121° (Kepler minus CAMRa) in IOP03 and −0.117° in IOP02. It is about 0.00° in IOP04–05.

The reason is in the Kepler `history` attribute. The L1 files for IOP01–03 were made on 3 Sep 2025 with
`revised_northangle = 55.5`. Those for IOP04–05 were made on 9 and 11 Sep with `revised_northangle = 55.62`. The
difference is **exactly 0.12°**.

**The mechanism (2026-12-01).** The Kepler raw METEK files record the radar's own north angle (`northangle`). The
only Kepler raw on the GWS is from COBALT (`/gws/ssde/j25a/ncas_radar/vol2/cjw/projects/cobalt/mom/`, the same
radar, `system` = B3XC23): `northangle` = 55.7 on 7 and 27 Jul 2025, and **55.62 from 1 Sep 2025** (the day before
IOP03; `20250901_124912.ppi.mmclx.gz`) through 1–3 Oct and 26 Nov 2025. There is no raw between 28 Jul and 31 Aug,
so the radar's setting changed somewhere in that window. kepler-radar-utils ignores the raw `northangle`: it sets
azimuth = raw antenna azimuth + `revised_northangle` (v1.0.0 `kepler_utils.py` l.419, and `fixed_angle` at l.329;
the default is 55.7, l.76). So IOP01–03 were processed with 55.5° while the radar was set to 55.62°, which puts their
azimuths 0.12° low; IOP04–05 used 55.62° and agree with CAMRa. `azimuth_correction` (55.9° in every file) is only a
metadata copy of the value passed to `cfradial_add_geometry_correction` (l.1095–1111), not the value applied to the
azimuths. Why 55.5° was used on 3 Sep is not documented anywhere we can see (searched 2026-12-01); only Chris could
say. The draft's Hannington-mast azimuth check (0.02°) has no date or recorded north angle.

**Corrected** in the Kepler L1 v1.0.1 files (`kasbex_essd.kepler_fix`): azimuth (and RHI `fixed_angle`) + (55.62 −
`revised_northangle`), i.e. +0.12° for IOP01–03 and 0 for IOP04–05; `azimuth_correction` = 55.62°. Applied to the
matched pairs this moves the IOP02–03 Δaz medians from −0.12° to about 0.00°. The matching outputs in this note
still use the v1.0.0 files.

### c) Missing middle RHIs in IOP03–04: confirmed, and the cause is known

**IOP log:** in IOP03–04, of each bracket of 4 CAMRa RHIs, only the first and last recorded rays; the middle two
recorded none. The cause was the PLC drive-control system not processing fast enough (Graham, 9 Sep 10:13Z). The
subcontractors fixed it before IOP05, and the bracketed RHIs were checked as good at 08:50Z on 11 Sep. The "dropped
scans" reported in IOP03 were partly a misreading of the logs, because a new cell can be prioritised in the middle of
a bracket.

**The data agree.** CAMRa raw RHI files with **0 rays** (count of 0-ray files / count with rays):

| IOP | Empty raw RHIs | Raw RHIs with rays | Note |
|---|---|---|---|
| IOP01 | 62 | 590 | |
| IOP02 | 6 | 190 | |
| IOP03 | 51 | 459 | |
| IOP04 | 44 | 257 | the raw for this day is incomplete (301 raw against 422 L1), so probably more |
| IOP05 | – | – | no CAMRa raw on the GWS |

No empty raw scan has an L1 file: on 20250902, 51 of the 52 raw RHIs without an L1 file have 0 rays (the other has
409 rays); on 20250909, 44 of 45 (the other has 10 rays). So the L1 processing drops the empty scans silently, and
nothing in the L1 marks them. Examples from IOP03: 09:27:12, 09:28:53, 09:45:53, 09:49:55. IOP01 also has 62 empty
scans, so the problem was not confined to IOP03–04. Either it started before IOP03, or IOP01 had another cause.

**Kepler shows where the empty scans were.** From IOP03 onwards the scheduler gave Kepler one RHI for each CAMRa RHI.
A Kepler RHI with no CAMRa partner therefore marks a CAMRa slot that recorded nothing:

| IOP | Kepler RHIs while both radars ran | No CAMRa partner |
|---|---|---|
| IOP03 | 481 | 128 (27%) |
| IOP04 | 59 | 23 (39%) |
| IOP05 | 559 | 16 (3%) |

In IOP03, 48 of the 51 empty CAMRa raw scans are followed within 0–60 s by a Kepler RHI with no partner (IOP04: 9 of
44, because Kepler only ran 10:19–11:28). IOP05's 3% fits the fix having worked: at IOP03's rate there would be about
120–150 Kepler RHIs without a partner, not 16. There is no IOP05 raw to confirm this directly. I have not checked
that the empty scans are always the middle two positions of a bracket.

The empty scans do not affect the matched pairs: they never became L1 files, so they were never candidates, and
every pair is between two scans with rays.

### d) Kepler starting at about 10:23 in IOP04: confirmed and explained, and the end of the day is missing too

The first Kepler RHI with valid pointing starts at **10:19:46**, and the first matched pair is at **10:20:02**
(CAMRa start). Kepler files from 06:57 to 09:45 exist, but all 60 have broken pointing (elevation about −960°,
`target_scan_rate = -1000`). Kepler then had a gap from 09:45 to 10:19.

**IOP log** for Kepler on 9 Sep:

- 08:20Z: NaNs.
- 08:50Z: restarted.
- 09:12Z: only down-RHIs, because a static bool was lost across a fork; fixed at 09:32Z.
- 09:30Z: no angle information; the position dispatcher needed reconnecting.
- 10:17Z: antenna not moving; fixed, and the home position reset.
- Working from 10:23Z.

This accounts for the broken pointing data from 06:57 to 09:45.

The last Kepler IOP04 file starts at 11:27:32. CAMRa continued until 15:58. The Kepler IOP04 L1 files were all
written between 13:15 and 13:17 UTC on 9 Sep, while the IOP was still going (`last_revised_date` / `history`). So
the **Kepler L1 for IOP04 was probably made from the raw data available at about 13:15, and was never regenerated
for the rest of the day**. No Kepler raw for KASBEX is on the GWS (COBALT's raw stops at 1 Sep 12:49).
**Mark (2026-12-01): the IOP04 afternoon and the 60 bad-pointing scans are unrecoverable; we don't have those data.**
The bad-pointing scans are left out of the corrected Kepler L1 v1.0.1.

### e) Interference sector at az ≈ 235°: confirmed by the IOP log; Kepler is almost certainly the source

**IOP log:** the interference was seen as banding about 10° wide in the IOP01 morning test PPI, strongest in LDR, and
in RHIs in that direction. In IOP03 at 14:45Z it was seen at 48 kHz. At 16:15Z Kepler was switched off, and CAMRa
RHIs at az 240° were then clean (quicklook `camra_rhi_20250902161126_AZ240.00.png`). So Kepler is almost certainly
the source.

**The data:** I tried two proxies before seeing the log. Neither used LDR, where the log says the interference was
strongest.

1. **High-elevation rays**, where the far gates are above any weather: CAMRa rays with el ≥ 10° beyond 160 km
   (above about 28 km), and Kepler rays with el ≥ 30° beyond 30 km (above about 15 km). I counted the fraction of
   these gates with SNR > 0 dB. No ray in any direction has more than 5% of such gates above 0 dB (47,891 CAMRa
   rays, 37,868 Kepler rays).
2. **Low-elevation noise floor** (el < 3°, outer half of the gates): for CAMRa, the 10th-percentile SNR per ray;
   for Kepler, the fraction of gates not masked. CAMRa's noise floor is raised at about 230–238° (the 90th percentile
   is −6 to −10 dB, against about −14 dB elsewhere), but **only on 20250819 between 08:16 and 10:41**. I first read
   this as weather. It is more likely the interference the log describes: it is the IOP01 morning, and the full test
   PPI was at 08:16:58. Kepler shows no sector that is raised on more than one day.

A check of CAMRa LDR in the 230–240° sector, with Kepler on and off, would test this directly. The CAMRa RHI
quicklooks for 20250909 and 20250911 are not readable by mmuetz.

### f) Example case: confirmed

The CAMRa RHI `ncas-radar-camra-1_cao_20250911-131817_rhi_l1_v1.0.1.nc` starts at **2025-09-11 13:18:17**
(ends 13:18:46, 66 rays, mean azimuth 5.654°). It matches Kepler
`ncas-mobile-ka-band-radar-1_cao_20250911-131835_rhi_l1_v1.0.0.nc`, which starts at **13:18:35**, **18 s later**
(azimuth 5.660°, Δaz = +0.006°). The next CAMRa scan (13:18:54, 6.549°) also matches a Kepler scan 18 s later
(13:19:12).

---

## 6. Code provenance

| Level / product | Code | Version / commit | Run by, when |
|---|---|---|---|
| CAMRa raw | `radar-camra-rec` (https://gate.chobs.rl.ac.uk/svn/radar-camra/trunk), command line in `history` | SVN Revision 62 | at the radar, in real time |
| CAMRa L1 v1.0.1 | camra-radar-utils, https://github.com/longlostjames/camra-radar-utils/releases/tag/v1.0.0 | v1.0.0 | cjwalden on sci-vm-03.jasmin.ac.uk, 7–8 Oct 2025 |
| Kepler raw | METEK `rx_client` (`/home/vin/WORK/MBR3_XCRL_B3XC/ews/rx_client/Debug/rx_client 20161014-1951`) | build 2016-10-14 | at the radar |
| Kepler L1 v1.0.0 | kepler-radar-utils, https://github.com/longlostjames/kepler-radar-utils/releases/tag/v1.0.0 | v1.0.0 | cjwalden: IOP01–03 on 3 Sep 2025, IOP04 on 9 Sep 13:15, IOP05 on 11 Sep 22:55 |
| Scan inventory, roses, range map, matched pairs | this repo, https://github.com/markmuetz/kasbex-essd, `remakefiles/kasbex_essd_analysis.py` | `0f7b9d3` (2026-10-15) | mmuetz on JASMIN |
| Origin of the matching algorithm | wescon-tools, https://github.com/ParaChute-UK/wescon-tools, `ctrl/remakefiles/kasbex_dev.py` | last commit to that file: `6d474b6` | |

The CEDA archiving notes recommend reprocessing Kepler with kepler-radar-utils v1.1.0 (product v1.0.1). If that is
done, the Kepler rows above, the 0.12° offset (5b) and probably IOP04 (5d) will all change. Rerun the pipeline and
update the counts in 3 and 4 afterwards.

---

## How this was made

Everything was read-only. To reproduce, with radar_env activated (see README.md):

```bash
python scripts/collect_l1_metadata.py <dir>   # reads every L1 file, writes <dir>/l1_files.csv and l1_rays.csv (~30 s with 16 processes)
python scripts/essd_paper_facts.py <dir>      # prints every number in this note
```

`essd_paper_facts.py` also reads the analysis outputs in `config.OUTDIR` (scan CSVs and `camra_kepler_matches.csv`),
the CAMRa raw files (every 20th raw RHI per day) and the CAMRa noise CSVs. The headers in the appendix are from
`ncdump -h`.

The 2026-11-20 additions are **not yet in `essd_paper_facts.py`**. They came from read-only checks run by hand. These
checks covered:

- the ray counts of every CAMRa raw RHI, and the raw files with no L1 file (5c);
- the Kepler RHIs with no CAMRa partner (5c);
- the CAMRa PPI azimuth spans (3);
- the Kepler `frequency`, `prt` and `VEL:field_limit_upper` in KASBEX and CCREST-M, the COBALT mmclx `lambda`, and
  kepler-radar-utils v1.0.0/v1.1.0 on GitHub (2).

The IOP log is `KASBEX IOP Summaries.docx` (campaign documents, on Mark's OneDrive).

---

## Appendix: `ncdump -h` headers

<details>
<summary>CAMRa L1: <code>ncas-radar-camra-1_cao_20250911-131817_rhi_l1_v1.0.1.nc</code></summary>

```
netcdf ncas-radar-camra-1_cao_20250911-131817_rhi_l1_v1.0.1 {
dimensions:
	time = UNLIMITED ; // (66 currently)
	range = 2663 ;
	sweep = 1 ;
	string_length = 32 ;
	frequency = 1 ;
variables:
	double time(time) ;
		time:units = "seconds since 2025-09-11T00:00:00Z" ;
		time:standard_name = "time" ;
		time:calendar = "gregorian" ;
		time:long_name = "time_since_time_reference" ;
		time:comment = "" ;
	float range(range) ;
		range:long_name = "distance_to_centre_of_each_range_gate" ;
		range:units = "metres" ;
		range:axis = "radial_range_coordinate" ;
		range:spacing_is_constant = "true" ;
		range:proposed_standard_name = "projection_range_coordinate" ;
		range:comment = "Range to centre of each bin" ;
		range:meters_to_center_of_first_gate = -526.7335f ;
	float azimuth(time) ;
		azimuth:long_name = "azimuth_angle_from_true_north" ;
		azimuth:units = "degrees" ;
		azimuth:axis = "radial_azimuth_coordinate" ;
		azimuth:comment = "Azimuth of antenna relative to true north" ;
		azimuth:proposed_standard_name = "ray_azimuth_angle" ;
	float elevation(time) ;
		elevation:long_name = "elevation_angle_from_horizontal_plane" ;
		elevation:units = "degrees" ;
		elevation:axis = "radial_elevation_coordinate" ;
		elevation:comment = "Elevation of antenna relative to the horizontal plane" ;
		elevation:proposed_standard_name = "ray_elevation_angle" ;
	float DBZ_H(time, range) ;
		DBZ_H:_FillValue = -9999.f ;
		DBZ_H:long_name = "radar_equivalent_reflectivity_factor_for_copolar_horizontal_receive_signal" ;
		DBZ_H:units = "dBZ" ;
		DBZ_H:proposed_standard_name = "radar_equivalent_reflectivity_factor_h" ;
	float VEL_H(time, range) ;
		VEL_H:_FillValue = -9999.f ;
		VEL_H:long_name = "radial_velocity_of_scatterers_away_from_instrument_for_copolar_horizontal_receive_signal" ;
		VEL_H:units = "m s-1" ;
		VEL_H:standard_name = "radial_velocity_of_scatterers_away_from_instrument_h" ;
		VEL_H:field_folds = "true" ;
		VEL_H:field_limit_lower = -7.45461514448029 ;
		VEL_H:field_limit_upper = 7.45461514448029 ;
	float VEL_V(time, range) ;
		VEL_V:_FillValue = -9999.f ;
		VEL_V:long_name = "radial_velocity_of_scatterers_away_from_instrument_for_copolar_vertical_receive_signal" ;
		VEL_V:units = "m s-1" ;
		VEL_V:standard_name = "radial_velocity_of_scatterers_away_from_instrument_v" ;
		VEL_V:field_folds = "true" ;
		VEL_V:field_limit_lower = -7.45461514448029 ;
		VEL_V:field_limit_upper = 7.45461514448029 ;
	float VEL_HV(time, range) ;
		VEL_HV:_FillValue = -9999.f ;
		VEL_HV:long_name = "radial_velocity_of_scatterers_away_from_instrument" ;
		VEL_HV:units = "m s-1" ;
		VEL_HV:standard_name = "radial_velocity_of_scatterers_away_from_instrument" ;
		VEL_HV:field_folds = "true" ;
		VEL_HV:field_limit_lower = -14.9092302889606 ;
		VEL_HV:field_limit_upper = 14.9092302889606 ;
	float ZDR(time, range) ;
		ZDR:_FillValue = -9999.f ;
		ZDR:long_name = "radar_differential_reflectivity_hv" ;
		ZDR:units = "dB" ;
		ZDR:proposed_standard_name = "radar_differential_reflectivity_hv" ;
	float LDR(time, range) ;
		LDR:_FillValue = -9999.f ;
		LDR:long_name = "radar_linear_depolarization_ratio" ;
		LDR:units = "dB" ;
		LDR:proposed_standard_name = "radar_linear_depolarization_ratio" ;
	float SPW_HV(time, range) ;
		SPW_HV:_FillValue = -9999.f ;
		SPW_HV:long_name = "radar_doppler_spectrum_width" ;
		SPW_HV:units = "m s-1" ;
		SPW_HV:proposed_standard_name = "radar_doppler_spectrum_width" ;
	float PHIDP(time, range) ;
		PHIDP:_FillValue = -9999.f ;
		PHIDP:long_name = "radar_differential_phase_hv" ;
		PHIDP:units = "degree" ;
		PHIDP:proposed_standard_name = "radar_differential_phase_hv" ;
	float CXC(time, range) ;
		CXC:_FillValue = -9999.f ;
		CXC:long_name = "radar_copolar_cross_correlation" ;
		CXC:units = "" ;
	float DDV(time, range) ;
		DDV:_FillValue = -9999.f ;
		DDV:long_name = "radar_differential_doppler_velocity" ;
		DDV:units = "" ;
	float PHI_HV(time, range) ;
		PHI_HV:_FillValue = -9999.f ;
		PHI_HV:long_name = "radar_absolute_phase" ;
		PHI_HV:units = "degree" ;
	float PHI_HVD(time, range) ;
		PHI_HVD:_FillValue = -9999.f ;
		PHI_HVD:long_name = "radar_standard_deviation_of_absolute_phase" ;
		PHI_HVD:units = "degree" ;
	float SNR_H(time, range) ;
		SNR_H:long_name = "radar_signal_to_noise_ratio_copolar_h" ;
		SNR_H:units = "dB" ;
		SNR_H:proposed_standard_name = "radar_signal_to_noise_ratio_copolar_h" ;
	float SNR_V(time, range) ;
		SNR_V:long_name = "radar_signal_to_noise_ratio_copolar_v" ;
		SNR_V:units = "dB" ;
		SNR_V:proposed_standard_name = "radar_signal_to_noise_ratio_copolar_v" ;
	float SNR_X(time, range) ;
		SNR_X:long_name = "radar_signal_to_noise_ratio_crosspolar_v" ;
		SNR_X:units = "dB" ;
		SNR_X:proposed_standard_name = "radar_signal_to_noise_ratio_crosspolar_v" ;
	byte QC_DBZ_H(time, range) ;
		QC_DBZ_H:long_name = "quality_control_flag_for_radar_equivalent_reflectivity_factor_h" ;
		QC_DBZ_H:units = "" ;
		QC_DBZ_H:flag_values = 0b, 1b, 2b, 4b, 8b ;
		QC_DBZ_H:flag_meanings = "good low_snr_h low_snr_v low_correlation high_spectrum_width" ;
		QC_DBZ_H:comment = "QC flags are additive: 0=good, 1=low SNR H-pol, 2=low SNR V-pol, 4=low correlation, 8=high spectrum width" ;
	byte QC_ZDR(time, range) ;
		QC_ZDR:long_name = "quality_control_flag_for_radar_differential_reflectivity_hv" ;
		QC_ZDR:units = "" ;
		QC_ZDR:flag_values = 0b, 1b, 2b, 4b ;
		QC_ZDR:flag_meanings = "good low_snr_h low_snr_v low_correlation" ;
		QC_ZDR:comment = "QC flags are additive: 0=good, 1=low SNR H-pol, 2=low SNR V-pol, 4=low correlation" ;
	byte QC_LDR(time, range) ;
		QC_LDR:long_name = "quality_control_flag_for_radar_linear_depolarization_ratio" ;
		QC_LDR:units = "" ;
		QC_LDR:flag_values = 0b, 1b, 16b ;
		QC_LDR:flag_meanings = "good low_snr_h low_snr_x" ;
		QC_LDR:comment = "QC flags are additive: 0=good, 1=low SNR H-pol, 16=low SNR X-pol" ;
	byte QC_VEL_HV(time, range) ;
		QC_VEL_HV:long_name = "quality_control_flag_for_radial_velocity_of_scatterers_away_from_instrument" ;
		QC_VEL_HV:units = "" ;
		QC_VEL_HV:flag_values = 0b, 1b, 2b, 8b ;
		QC_VEL_HV:flag_meanings = "good low_snr_h low_snr_v high_spectrum_width" ;
		QC_VEL_HV:comment = "QC flags are additive" ;
	byte QC_CXC(time, range) ;
		QC_CXC:long_name = "quality_control_flag_for_radar_copolar_cross_correlation" ;
		QC_CXC:units = "" ;
		QC_CXC:flag_values = 0b, 1b, 2b ;
		QC_CXC:flag_meanings = "good low_snr_h low_snr_v" ;
		QC_CXC:comment = "QC flags are additive" ;
	byte QC_PHIDP(time, range) ;
		QC_PHIDP:long_name = "quality_control_flag_for_radar_differential_phase_hv" ;
		QC_PHIDP:units = "" ;
		QC_PHIDP:flag_values = 0b, 1b, 2b, 4b ;
		QC_PHIDP:flag_meanings = "good low_snr_h low_snr_v low_correlation" ;
		QC_PHIDP:comment = "QC flags are additive" ;
	byte QC_SPW_HV(time, range) ;
		QC_SPW_HV:long_name = "quality_control_flag_for_radar_doppler_spectrum_width" ;
		QC_SPW_HV:units = "" ;
		QC_SPW_HV:flag_values = 0b, 1b ;
		QC_SPW_HV:flag_meanings = "good low_snr_h" ;
		QC_SPW_HV:comment = "QC flags: 0=good, 1=low SNR H-pol" ;
	int sweep_number(sweep) ;
		sweep_number:long_name = "sweep number" ;
		sweep_number:units = "" ;
	float fixed_angle(sweep) ;
		fixed_angle:long_name = "target angle for sweep" ;
		fixed_angle:units = "degrees" ;
	int sweep_start_ray_index(sweep) ;
		sweep_start_ray_index:long_name = "index of first ray in sweep, 0-based" ;
		sweep_start_ray_index:units = "" ;
	int sweep_end_ray_index(sweep) ;
		sweep_end_ray_index:long_name = "index of last ray in sweep, 0-based" ;
		sweep_end_ray_index:units = "" ;
	char sweep_mode(sweep, string_length) ;
		sweep_mode:long_name = "sweep mode" ;
		sweep_mode:comment = "Options are: \"sector\", \"coplane\", \"rhi\", \"vertical_pointing\", \"idle\", \"azimuth_surveillance\", \"elevation_surveillance\", \"sunscan\", \"pointing\", \"manual_ppi\", \"manual_rhi\"" ;
		sweep_mode:units = "" ;
	float prt(time) ;
		prt:long_name = "pulse repetition time" ;
		prt:units = "seconds" ;
		prt:comments = "Pulse repetition time. For staggered prt, also see prt_ratio." ;
		prt:meta_group = "instrument_parameters" ;
	float pulse_width(time) ;
		pulse_width:long_name = "pulse width" ;
		pulse_width:units = "seconds" ;
		pulse_width:comments = "Pulse width" ;
		pulse_width:meta_group = "instrument_parameters" ;
	float radar_beam_width_h ;
		radar_beam_width_h:long_name = "antenna beam width h polarization" ;
		radar_beam_width_h:units = "degrees" ;
		radar_beam_width_h:meta_group = "radar_parameters" ;
	float radar_beam_width_v ;
		radar_beam_width_v:long_name = "antenna beam width v polarization" ;
		radar_beam_width_v:units = "degrees" ;
		radar_beam_width_v:meta_group = "radar_parameters" ;
	double latitude ;
		latitude:long_name = "latitude" ;
		latitude:units = "degrees_north" ;
		latitude:standard_name = "latitude" ;
	double longitude ;
		longitude:long_name = "longitude" ;
		longitude:units = "degrees_east" ;
		longitude:standard_name = "longitude" ;
	double altitude ;
		altitude:long_name = "altitude" ;
		altitude:units = "metres" ;
		altitude:standard_name = "altitude" ;
		altitude:comment = "Altitude of the centre of rotation of the antenna above the geoid using the WGS84 ellipsoid and EGM2008 geoid model" ;
	char time_coverage_start(string_length) ;
		time_coverage_start:long_name = "UTC time of first ray in the file" ;
		time_coverage_start:units = "" ;
	char time_coverage_end(string_length) ;
		time_coverage_end:long_name = "UTC time of last ray in the file" ;
		time_coverage_end:units = "" ;
	char time_reference(string_length) ;
		time_reference:long_name = "UTC time reference" ;
		time_reference:units = "" ;
	int volume_number ;
		volume_number:units = "" ;
		volume_number:long_name = "data_volume_index_number" ;
	double altitude_agl ;
		altitude_agl:long_name = "altitude_above_ground_level" ;
		altitude_agl:units = "metres" ;

// global attributes:
		:comment = " " ;
		:instrument_name = "ncas-radar-camra-1" ;
		:field_names = "DBZ_H, VEL_H, VEL_V, VEL_HV, ZDR, LDR, SPW_HV, PHIDP, CXC, DDV, PHI_HV, PHI_HVD, SNR_H, SNR_V, SNR_X, QC_DBZ_H, QC_ZDR, QC_LDR, QC_VEL_HV, QC_CXC, QC_PHIDP, QC_SPW_HV" ;
		:scan_name = "rhi" ;
		:last_revised_date = "2025-10-07T21:31:07" ;
		:Conventions = "NCAS-Radar-1.0 CfRadial-1.4 instrument_parameters radar_parameters geometry_correction" ;
		:title = "Moment data from the Chilbolton Advanced Meteorological Radar (CAMRa)" ;
		:institution = "National Centre for Atmospheric Science (NCAS) and Science and Technology Facilities Council (STFC) as part of UK Research and Innovation (UKRI)" ;
		:references = "https://doi.org/10.1049/ecej:19940205; http://purl.org/net/epubs/work/63318; https://doi.org/10.1109/IGARSS.2006.429; https://doi.org/10.3390/atmos10110714;" ;
		:source = "NCAS S-Band CAMRa Weather Radar unit 1" ;
		:product_version = "v1.0.1" ;
		:processing_level = "1" ;
		:licence = "This dataset is released for use under the Open Government Licence, OGL-UK-3.0 (see https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)." ;
		:acknowledgement = "This dataset was developed during Ka- and S-band Experiment (KASBEX). \nIt uses instrumentation provided by the Atmospheric Measurement and Observation Facility (AMOF), part of NERC National Capability.\nUsers should acknowledge the National Centre for Atmospheric Science (NCAS) as the data provider." ;
		:platform = "cao" ;
		:platform_type = "stationary_platform" ;
		:location_keywords = "Chilbolton, Hampshire, England" ;
		:platform_is_mobile = "false" ;
		:deployment_mode = "land" ;
		:platform_altitude = "84 m (orthometric height above EGM2008 geoid)" ;
		:creator_name = "Chris Walden" ;
		:creator_email = "chris.walden@ncas.ac.uk" ;
		:creator_url = "https://orcid.org/0000-0002-5718-466X" ;
		:instrument_software = "https://gate.chobs.rl.ac.uk/svn/radar-camra/trunk (radar-camra-rec)" ;
		:instrument_software_version = "Revision 62" ;
		:instrument_manufacturer = "Rutherford Appleton Laboratory" ;
		:instrument_model = "CAMRa" ;
		:instrument_serial_number = "N/A" ;
		:instrument_pid = "N/A" ;
		:project = "Ka- and S-band Experiment (KASBEX)" ;
		:project_principal_investigator = "Mark Muetzelfeldt" ;
		:project_principal_investigator_email = "mark.muetzelfeldt@reading.ac.uk" ;
		:project_principal_investigator_url = "https://orcid.org/0000-0002-6851-7351" ;
		:processing_software_url = "https://github.com/longlostjames/camra-radar-utils/releases/tag/v1.0.0" ;
		:processing_software_version = "v1.0.0" ;
		:time_coverage_start = "2025-09-11T13:18:17Z" ;
		:time_coverage_end = "2025-09-11T13:18:46Z" ;
		:geospatial_bounds = "Bounding box: 51.1398N -1.4378E, 52.9245N -1.1447E" ;
		:history = "Tue Oct  7 21:31:07 2025 - user:cjwalden machine: sci-vm-03.jasmin.ac.uk Add NCAS metadata\nTue Oct  7 21:31:07 2025 - user:cjwalden machine: sci-vm-03.jasmin.ac.uk Merge single sweep files into cfradial file\nThu Sep 11 13:18:14 2025 - /usr/local/bin/radar-camra-rec -rhi 0 14.1166666666667 -scan_angle 365.65 -gates 5 2668 -gate_spacing 2 -doppler_spacing 8 -cellsize 1 -sv 0.5 -pulse_pairs 128 -op rad -id 0 -file 1 -scan 576 -date 20250911131814 " ;
}
```
</details>

<details>
<summary>Kepler L1: <code>ncas-mobile-ka-band-radar-1_cao_20250911-092210_rhi_l1_v1.0.0.nc</code></summary>

```
netcdf ncas-mobile-ka-band-radar-1_cao_20250911-092210_rhi_l1_v1.0.0 {
dimensions:
	time = UNLIMITED ; // (519 currently)
	range = 637 ;
	sweep = 1 ;
	string_length = 32 ;
	frequency = 1 ;
variables:
	double time(time) ;
		time:units = "seconds since 2025-09-11T00:00:00Z" ;
		time:standard_name = "time" ;
		time:calendar = "gregorian" ;
		time:long_name = "time in seconds since time_reference" ;
		time:comment = "" ;
	float range(range) ;
		range:long_name = "distance to centre of each range gate" ;
		range:units = "metres" ;
		range:standard_name = "projection_range_coordinate" ;
		range:axis = "radial_range_coordinate" ;
		range:spacing_is_constant = "true" ;
		range:proposed_standard_name = "projection_range_coordinate" ;
		range:comment = "Range to centre of each bin" ;
		range:meters_to_center_of_first_gate = 239.84f ;
	float azimuth(time) ;
		azimuth:long_name = "sensor to target azimuth angle" ;
		azimuth:units = "degrees" ;
		azimuth:standard_name = "beam_azimuth_angle" ;
		azimuth:axis = "radial_azimuth_coordinate" ;
		azimuth:comment = "Azimuth of antenna relative to true north" ;
		azimuth:proposed_standard_name = "sensor_to_target_azimuth_angle" ;
	float elevation(time) ;
		elevation:long_name = "sensor to target elevation angle" ;
		elevation:units = "degrees" ;
		elevation:standard_name = "beam_elevation_angle" ;
		elevation:axis = "radial_elevation_coordinate" ;
		elevation:comment = "Elevation of antenna relative to the horizontal plane" ;
		elevation:proposed_standard_name = "sensor_to_target_elevation_angle" ;
	float scan_rate(time) ;
		scan_rate:long_name = "antenna angle scan rate" ;
		scan_rate:units = "degrees_per_second" ;
	byte antenna_transition(time) ;
		antenna_transition:long_name = "antenna is in transition between sweeps" ;
		antenna_transition:comment = "1 if antenna is in transition, 0 otherwise" ;
		antenna_transition:units = "" ;
	float DBZ(time, range) ;
		DBZ:_FillValue = -9999.f ;
		DBZ:long_name = "radar equivalent reflectivity factor" ;
		DBZ:units = "dBZ" ;
		DBZ:standard_name = "equivalent_reflectivity_factor" ;
		DBZ:proposed_standard_name = "radar_equivalent_reflectivity_factor" ;
	float VEL(time, range) ;
		VEL:_FillValue = -9999.f ;
		VEL:long_name = "radial velocity of scatterers away from instrument" ;
		VEL:units = "m s-1" ;
		VEL:standard_name = "radial_velocity_of_scatterers_away_from_instrument" ;
		VEL:field_folds = "true" ;
		VEL:field_limit_lower = -7.03655791003257 ;
		VEL:field_limit_upper = 7.03655791003257 ;
	float WIDTH(time, range) ;
		WIDTH:_FillValue = -9999.f ;
		WIDTH:long_name = "radar doppler spectrum width" ;
		WIDTH:units = "m s-1" ;
		WIDTH:proposed_standard_name = "radar_doppler_spectrum_width" ;
	float LDR(time, range) ;
		LDR:_FillValue = -9999.f ;
		LDR:long_name = "radar linear depolarization ratio" ;
		LDR:units = "dB" ;
		LDR:proposed_standard_name = "radar_linear_depolarization_ratio" ;
	float SNR(time, range) ;
		SNR:_FillValue = -9999.f ;
		SNR:long_name = "radar signal to noise ratio" ;
		SNR:units = "dB" ;
		SNR:proposed_standard_name = "radar_signal_to_noise_ratio" ;
	float RHOHX(time, range) ;
		RHOHX:_FillValue = -9999.f ;
		RHOHX:long_name = "co- to cross-polar correlation ratio for horizontal transmitted polarization" ;
		RHOHX:units = "" ;
		RHOHX:proposed_standard_name = "co_to_cross_polar_correlation_ratio_h" ;
	float PHIHX(time, range) ;
		PHIHX:_FillValue = -9999.f ;
		PHIHX:long_name = "cross-polar differential phase" ;
		PHIHX:units = "degrees" ;
		PHIHX:proposed_standard_name = "cross_polar_differential_phase" ;
	int sweep_number(sweep) ;
		sweep_number:long_name = "Sweep number" ;
		sweep_number:units = "count" ;
		sweep_number:standard_name = "sweep_number" ;
	float fixed_angle(sweep) ;
		fixed_angle:long_name = "Target angle for sweep" ;
		fixed_angle:units = "degrees" ;
		fixed_angle:standard_name = "target_fixed_angle" ;
	int sweep_start_ray_index(sweep) ;
		sweep_start_ray_index:long_name = "Index of first ray in sweep, 0-based" ;
		sweep_start_ray_index:units = "count" ;
	int sweep_end_ray_index(sweep) ;
		sweep_end_ray_index:long_name = "Index of last ray in sweep, 0-based" ;
		sweep_end_ray_index:units = "count" ;
	char sweep_mode(sweep, string_length) ;
		sweep_mode:long_name = "Sweep mode" ;
		sweep_mode:standard_name = "sweep_mode" ;
		sweep_mode:comment = "Options are: \"sector\", \"coplane\", \"rhi\", \"vertical_pointing\", \"idle\", \"azimuth_surveillance\", \"elevation_surveillance\", \"sunscan\", \"pointing\", \"manual_ppi\", \"manual_rhi\"" ;
		sweep_mode:units = "" ;
	float target_scan_rate(sweep) ;
		target_scan_rate:long_name = "target scan rate for sweep" ;
		target_scan_rate:units = "degrees_per_second" ;
	float prt(time) ;
		prt:long_name = "Pulse repetition time" ;
		prt:units = "seconds" ;
		prt:comments = "Pulse repetition time. For staggered prt, also see prt_ratio." ;
		prt:meta_group = "instrument_parameters" ;
	float pulse_width(time) ;
		pulse_width:long_name = "Pulse width" ;
		pulse_width:units = "seconds" ;
		pulse_width:comments = "Pulse width" ;
		pulse_width:meta_group = "instrument_parameters" ;
	float radar_measured_transmit_power_h(time) ;
	float latitude ;
		latitude:long_name = "Latitude" ;
		latitude:units = "degrees_north" ;
		latitude:standard_name = "Latitude" ;
	float longitude ;
		longitude:long_name = "Longitude" ;
		longitude:units = "degrees_east" ;
		longitude:standard_name = "Longitude" ;
	float altitude ;
		altitude:long_name = "Altitude" ;
		altitude:units = "metres" ;
		altitude:standard_name = "Altitude" ;
		altitude:positive = "up" ;
		altitude:comment = "Altitude of the centre of rotation of the antenna above the geoid using the WGS84 ellipsoid and EGM2008 geoid model" ;
	char time_coverage_start(string_length) ;
		time_coverage_start:long_name = "UTC time of first ray in the file" ;
		time_coverage_start:units = "unitless" ;
	char time_coverage_end(string_length) ;
		time_coverage_end:long_name = "UTC time of last ray in the file" ;
		time_coverage_end:units = "unitless" ;
	char time_reference(string_length) ;
		time_reference:long_name = "UTC time reference" ;
		time_reference:units = "unitless" ;
	int volume_number ;
		volume_number:long_name = "Volume number" ;
		volume_number:units = "unitless" ;
	float frequency(frequency) ;
		frequency:standard_name = "radiation_frequency" ;
		frequency:long_name = "frequency of transmitted radiation" ;
		frequency:units = "s-1" ;
		frequency:meta_group = "instrument_parameters" ;
	float azimuth_correction ;
		azimuth_correction:long_name = "azimuth correction applied" ;
		azimuth_correction:units = "degrees" ;
		azimuth_correction:meta_group = "geometry_correction" ;
		azimuth_correction:comment = "Azimuth correction applied. North angle relative to instrument home azimuth." ;

// global attributes:
		:comment = "" ;
		:instrument_name = "ncas-mobile-ka-band-radar-1" ;
		:field_names = "DBZ, VEL, WIDTH, LDR, SNR, RHOHX, PHIHX" ;
		:time_coverage_start = "2025-09-11T09:22:10Z" ;
		:time_coverage_end = "2025-09-11T09:22:50Z" ;
		:Conventions = "NCAS-Radar-1.0 CfRadial-1.4 instrument_parameters radar_parameters geometry_correction" ;
		:title = "Moment data from NCAS Mobile Ka-band Radar (Kepler)" ;
		:institution = "National Centre for Atmospheric Science (NCAS) and Science and Technology Facilities Council (STFC) as part of UK Research and Innovation (UKRI)" ;
		:references = "www.metek.de" ;
		:source = "NCAS Mobile Ka-band Radar unit 1" ;
		:product_version = "v1.0.0" ;
		:processing_level = "1" ;
		:licence = "This dataset is released for use under the Open Government Licence, OGL-UK-3.0 (see https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)." ;
		:creator_name = "Chris Walden" ;
		:creator_email = "chris.walden@ncas.ac.uk" ;
		:creator_url = "https://orcid.org/0000-0002-5718-466X" ;
		:project_principal_investigator = "Mark Muetzelfeldt" ;
		:project_principal_investigator_email = "mark.muetzelfeldt@reading.ac.uk" ;
		:platform = "CAO" ;
		:platform_type = "stationary_platform" ;
		:location_keywords = "Chilbolton, Hampshire, England" ;
		:platform_is_mobile = "false" ;
		:deployment_mode = "land" ;
		:processing_software_url = "https://github.com/longlostjames/kepler-radar-utils/releases/tag/v1.0.0" ;
		:processing_software_version = "v1.0.0" ;
		:instrument_software = "rx_client" ;
		:instrument_software_version = "/home/vin/WORK/MBR3_XCRL_B3XC/ews/rx_client/Debug/rx_client 20161014-1951" ;
		:geospatial_bounds = "Bounding box: 50.86N -1.44E, 51.14N -1.13E" ;
		:last_revised_date = "2025-09-11T22:56:16Z" ;
		:date_created = "2025-09-11T22:56:16Z" ;
		:history = "Thu Sep 11 22:56:16 2025 - user:cjwalden machine:unknown KASBEX: Single-sweep RHI conversion, azimuth=145.7deg, revised_northangle=55.62deg" ;
}
```
</details>

<details>
<summary>CAMRa raw: <code>radar-camra_20250909084937_rhi-raw.nc</code></summary>

```
netcdf radar-camra_20250909084937_rhi-raw {
dimensions:
	time = UNLIMITED ; // (54 currently)
	range = 2663 ;
	unaveraged_range = 2663 ;
variables:
	int file_state ;
		file_state:chilbolton_standard_name = "current_state_of_file" ;
		file_state:long_name = "current state of file" ;
	float latitude ;
		latitude:chilbolton_standard_name = "latitude" ;
		latitude:long_name = "latitude of the antenna" ;
		latitude:C_format = "%.4f" ;
		latitude:units = "degree_north" ;
	float longitude ;
		longitude:chilbolton_standard_name = "longitude" ;
		longitude:long_name = "longitude of the antenna" ;
		longitude:C_format = "%.4f" ;
		longitude:units = "degree_east" ;
	float height ;
		height:chilbolton_standard_name = "height" ;
		height:long_name = "height of the elevation axis above mean sea level (Ordnance Survey Great Britain)" ;
		height:C_format = "%.0f" ;
		height:units = "m" ;
	float frequency ;
		frequency:chilbolton_standard_name = "frequency" ;
		frequency:long_name = "frequency of transmitted radiation" ;
		frequency:C_format = "%.4f" ;
		frequency:units = "GHz" ;
	float prf ;
		prf:chilbolton_standard_name = "pulse_repetition_frequency" ;
		prf:long_name = "pulse repetition frequency" ;
		prf:units = "Hz" ;
	float beamwidthH ;
		beamwidthH:chilbolton_standard_name = "horizontal_angular_beamwidth" ;
		beamwidthH:long_name = "horizontal angular beamwidth" ;
		beamwidthH:units = "degree" ;
	float beamwidthV ;
		beamwidthV:chilbolton_standard_name = "vertical angular beamwidth" ;
		beamwidthV:long_name = "vertical angular beamwidth" ;
		beamwidthV:units = "degree" ;
	float antenna_diameter ;
		antenna_diameter:chilbolton_standard_name = "antenna_diameter" ;
		antenna_diameter:long_name = "antenna diameter" ;
		antenna_diameter:units = "m" ;
		antenna_diameter:antennae_separation = 0.f ;
	float pulse_period ;
		pulse_period:chilbolton_standard_name = "pulse_period" ;
		pulse_period:long_name = "pulse period" ;
		pulse_period:units = "us" ;
	float transmit_power ;
		transmit_power:chilbolton_standard_name = "peak_transmitted_power" ;
		transmit_power:long_name = "peak transmitted power" ;
		transmit_power:units = "W" ;
	float clock ;
		clock:chilbolton_standard_name = "clock" ;
		clock:long_name = "clock input to ISACTRL" ;
		clock:units = "Hz" ;
		clock:clock_divfactor = 2 ;
	float range(range) ;
		range:long_name = "distance from the antenna to the middle of each range gate" ;
		range:units = "m" ;
		range:range_offset = -864.f ;
		range:gates_range_averaged = 1 ;
		range:gate_width = 74.94811f ;
	float unaveraged_range(unaveraged_range) ;
		unaveraged_range:long_name = "distance from the antenna to the middle of each range gate" ;
		unaveraged_range:units = "m" ;
		unaveraged_range:range_offset = -864.f ;
		unaveraged_range:gate_width = 74.94811f ;
	float time(time) ;
		time:chilbolton_standard_name = "time" ;
		time:long_name = "time" ;
		time:C_format = "%.2f" ;
		time:units = "seconds since 2025-09-09 00:00:00 +00:00" ;
	float dish_time(time) ;
		dish_time:chilbolton_standard_name = "dish_time" ;
		dish_time:long_name = "dish_time" ;
		dish_time:units = "seconds since 2025-09-09 00:00:00 +00:00" ;
	float elevation(time) ;
		elevation:long_name = "elevation angle above the horizon at the start of the beamwidth" ;
		elevation:C_format = "%.3f" ;
		elevation:units = "degree" ;
	float azimuth(time) ;
		azimuth:long_name = "azimuth angle clockwise from the grid north at the start of the beamwidth" ;
		azimuth:C_format = "%.3f" ;
		azimuth:units = "degree" ;
		azimuth:azimuth_offset = 0.f ;
	float ZED_H(time, range) ;
		ZED_H:chilbolton_standard_name = "radar_reflectivity_factor_at_horizontal_polarisation" ;
		ZED_H:long_name = "radar reflectivity factor at horizontal polarisation" ;
		ZED_H:units = "dBZ" ;
		ZED_H:applied_calibration_offset = 7.3f ;
		ZED_H:missing_value = -999.f ;
		ZED_H:_FillValue = -999.f ;
	float ZDR(time, range) ;
		ZDR:chilbolton_standard_name = "differential_reflectivity" ;
		ZDR:long_name = "differential reflectivity" ;
		ZDR:units = "dB" ;
		ZDR:applied_calibration_offset = 0.62f ;
		ZDR:missing_value = -999.f ;
		ZDR:_FillValue = -999.f ;
	float LDR(time, range) ;
		LDR:chilbolton_standard_name = "linear_depolarisation_ratio" ;
		LDR:long_name = "linear depolarisation ratio" ;
		LDR:units = "dB" ;
		LDR:missing_value = -999.f ;
		LDR:_FillValue = -999.f ;
	float CXC(time, range) ;
		CXC:chilbolton_standard_name = "copolar_cross_correlation_coefficient" ;
		CXC:long_name = "copolar cross correlation coefficient" ;
		CXC:units = "" ;
		CXC:missing_value = -999.f ;
		CXC:_FillValue = -999.f ;
	float unaveragedCXC(time, unaveraged_range) ;
		unaveragedCXC:chilbolton_standard_name = "unaveraged_copolar_cross_correlation_coefficient" ;
		unaveragedCXC:long_name = "unaveraged copolar cross correlation coefficient" ;
		unaveragedCXC:units = "" ;
		unaveragedCXC:missing_value = -999.f ;
		unaveragedCXC:_FillValue = -999.f ;
	float PDP(time, range) ;
		PDP:chilbolton_standard_name = "differential_phase_shift" ;
		PDP:long_name = "differential phase shift" ;
		PDP:units = "degree" ;
		PDP:missing_value = -999.f ;
		PDP:_FillValue = -999.f ;
	float VEL_HV(time, range) ;
		VEL_HV:chilbolton_standard_name = "radial_velocity_of_scatterers_away_from_instrument_at_horizontal_and_vertical_polarisation" ;
		VEL_HV:long_name = "radial velocity of scatterers away from instrument at horizontal and vertical polarisation" ;
		VEL_HV:units = "m s-1" ;
		VEL_HV:folding_velocity = 14.90923f ;
		VEL_HV:missing_value = -999.f ;
		VEL_HV:_FillValue = -999.f ;
	float VEL_H(time, range) ;
		VEL_H:chilbolton_standard_name = "radial_velocity_of_scatterers_away_from_instrument_at_horizontal_polarisation" ;
		VEL_H:long_name = "radial velocity of scatterers away from instrument at horizontal polarisation" ;
		VEL_H:units = "m s-1" ;
		VEL_H:folding_velocity = 7.454615f ;
		VEL_H:missing_value = -999.f ;
		VEL_H:_FillValue = -999.f ;
	float VEL_V(time, range) ;
		VEL_V:chilbolton_standard_name = "radial_velocity_of_scatterers_away_from_instrument_at_vertical_polarisation" ;
		VEL_V:long_name = "radial velocity of scatterers away from instrument at vertical polarisation" ;
		VEL_V:units = "m s-1" ;
		VEL_V:folding_velocity = 7.454615f ;
		VEL_V:missing_value = -999.f ;
		VEL_V:_FillValue = -999.f ;
	float DDV(time, range) ;
		DDV:chilbolton_standard_name = "differential_doppler_velocity" ;
		DDV:long_name = "differential doppler velocity" ;
		DDV:units = "m s-1" ;
		DDV:missing_value = -999.f ;
		DDV:_FillValue = -999.f ;
	float SPW_HV(time, range) ;
		SPW_HV:chilbolton_standard_name = "doppler_spectral_width_at_horizontal_and_vertical_polarisation" ;
		SPW_HV:long_name = "doppler spectral width at horizontal and vertical polarisation" ;
		SPW_HV:units = "m s-1" ;
		SPW_HV:missing_value = -999.f ;
		SPW_HV:_FillValue = -999.f ;
	float PHI_HV(time, range) ;
		PHI_HV:chilbolton_standard_name = "absolute_phase_at_horizontal_and_vertical_polarisation" ;
		PHI_HV:long_name = "absolute phase at horizontal and vertical polarisation" ;
		PHI_HV:units = "degree" ;
		PHI_HV:missing_value = -999.f ;
		PHI_HV:_FillValue = -999.f ;
	float PHI_HVD(time, range) ;
		PHI_HVD:chilbolton_standard_name = "standard_deviation_of_absolute_phase_at_horizontal_and_vertical_polarisation" ;
		PHI_HVD:long_name = "standard_deviation_of_absolute phase at horizontal and vertical polarisation" ;
		PHI_HVD:units = "degree" ;
		PHI_HVD:missing_value = -999.f ;
		PHI_HVD:_FillValue = -999.f ;

// global attributes:
		:radar = "CAMRA" ;
		:source = "3-GHz Advanced Meteorological Radar (CAMRa)" ;
		:history = "Tue Sep 09 08:49:38 2025 - /usr/local/bin/radar-camra-rec -rhi 0 11.4166666666667 -scan_angle 110.85 -gates 5 2668 -gate_spacing 2 -doppler_spacing 8 -cellsize 1 -sv 0.5 -pulse_pairs 128 -op rad -id 0 -file 1 -scan 1811 -date 20250909084937 " ;
		:file_number = 1 ;
		:scan_number = 1811 ;
		:scantype = "RHI" ;
		:experiment_id = 0 ;
		:operator = "rad" ;
		:scan_velocity = 0.5f ;
		:min_range = -526.7335f ;
		:max_range = 198985.1f ;
		:min_angle = 0.f ;
		:max_angle = 11.41667f ;
		:scan_angle = 110.85f ;
		:scan_datetime = "20250909084937" ;
		:ADC_bits_per_sample = 12 ;
		:samples_per_pulse = 2663 ;
		:pulses_per_daq_cycle = 256 ;
		:ADC_channels = 8 ;
		:delay_clocks = 8 ;
		:pulses_per_ray = 256 ;
		:pulse_compression = 0 ;
		:extra_attenuation = 0.f ;
		:radar_constant = 64.7f ;
		:receiver_gain = 45.5f ;
		:cable_losses = 4.8f ;
		:year = 2025 ;
		:month = 9 ;
		:day = 9 ;
		:British_National_Grid_Reference = "SU394386" ;
}
```
</details>
