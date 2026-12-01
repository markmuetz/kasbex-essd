# Getting the KASBEX CAMRa/Kepler L1 data ready for CEDA

Findings from 2026-10-15. The ESSD paper needs the CAMRa and Kepler L1 data archived at CEDA with DOIs.

## Summary (2026-12-01)

Chris Walden is unavailable, so the KASBEX team will correct the Kepler data and make the CEDA deposit itself. This
is not ideal (the data lineage is less clean than a reprocessing by the data creator), but the evidence for both
data corrections is now strong enough (`notes/essd_paper_data_facts.md`, sections 2 and 5b).

- **CAMRa L1 (v1.0.1)**: all 2,555 files (RHI and PPI, five IOPs) pass checksit (full run, 2026-12-01). Same
  processing chain and format as the published WOEST CAMRa dataset. Deposit as is.
- **Kepler L1 v1.0.0**: all 1,539 files fail checksit with the same 20 metadata errors. It also has two data errors:
  - the **north angle**: IOP01–03 were processed with 55.5° but the radar was set to 55.62°, so their azimuths are
    0.12° low;
  - the **frequency**: 35.5 GHz is a default; the radar's wavelength gives 35.149 GHz.
- **Kepler L1 v1.0.1 (corrected)**: `scripts/fix_kepler_l1.py` (logic in `kasbex_essd.kepler_fix`) fixes the north
  angle, the frequency and the 20 metadata errors, and leaves out the 60 bad-pointing scans on 20250909. Output:
  1,479 files, 3.26 GB, in
  `/gws/ssde/j25b/parachute/mmuetz/data/kasbex/ceda_staging/ncas-mobile-ka-band-radar-1/v1.0.1/<YYYYMMDD>/`, with
  `manifest.csv` (written or skipped, and the azimuth shift applied to each file) and `checksit.csv`. **All 1,479
  pass checksit.** No other data values were changed; this was checked variable by variable on sample files.
- **Unrecoverable** (Mark, 2026-12-01): the 60 Kepler bad-pointing scans and the Kepler IOP04 afternoon. The data
  don't exist.
- `remakefiles/data_validation.py` runs checksit plus simple data-value checks on every L1 file and writes
  `validation/validation_report.md` under `config.OUTDIR`. The full run was done on 2026-12-01.

## Existing CEDA radar datasets (templates)

Both are by Chris Walden, from the same instruments at the Chilbolton Atmospheric Observatory (CAO). On JASMIN the
archive is mounted at `/badc` (downloading over HTTP needs a CEDA login).

| Dataset | DOI / status | Archive path |
|---|---|---|
| [WOEST CAMRa RHI/PPI, Level 1, v1.0.1 (20230602-20230825)](https://catalogue.ceda.ac.uk/uuid/6c22eae41b52429eb23f00272c3e1baf) | 10.5285/6c22eae41b52429eb23f00272c3e1baf (published 2025) | `/badc/ncas-cao/data/ncas-radar-camra-1/20230602_woest/v1.0.1/level1/{iop,sop,other}/YYYY/MM/DD/` |
| [CCREST-M Kepler, v1.0.1 (20240201-20240408)](https://catalogue.ceda.ac.uk/uuid/17f2e296917f4c6f9fdbf0326f907a5c) | preview, no DOI yet | `/badc/ncas-cao/data/ncas-mobile-ka-band-radar-1/20240201_ccrest-m/v1.0.1/YYYYMMDD/` |

Pattern: `/badc/ncas-cao/data/<instrument>/<start date>_<project>/<version>/...`, one catalogue record per
instrument, `00README_catalogue_and_licence.txt` in each version directory, OGL v3 licence. Both records state that
the data were checked for compliance with the NCAS Data Standards.

Older NCAS X-band radar datasets with DOIs: [RAINS](https://csw.ceda.ac.uk/geonetwork/srv/api/records/c86c0daa2e654beda74a79d17624f160),
[RAIN-E](https://hosted-metadata.bgs.ac.uk/geonetwork/srv/api/records/bd860cadea1344ee83af32887a135d67),
[ICE-D](https://csw.ceda.ac.uk/geonetwork/srv/api/records/55b5d76a7edb42e39933c1edc37f7b90),
[MICROSCOPE](https://csw-nerc1.ceda.ac.uk/geonetwork/srv/api/records/4bb383b7d6ca421bbedd57b8097d5664).

## The standard and the checker

- [NCAS-Radar data standard](https://datahelp.ncas.ac.uk/article/5195-quick-guide-c-ncas-radar)
  ([full spec](https://ncas-radar-data-standard.readthedocs.io)): CF-Radial 1.4 based, for radar/lidar data in polar
  coordinates. Our files declare `Conventions = "NCAS-Radar-1.0 CfRadial-1.4 ..."`.
- [checksit](https://datahelp.ncas.ac.uk/article/5200-quick-guide-checksit-compliance-checking-tool)
  ([GitHub](https://github.com/cedadev/checksit)) is installed on JASMIN:
  `/apps/jasmin/community/checksit/checksit check <file.nc>`. The wrapper takes ~80 s per file, mostly the spell
  check. Calling the venv directly with `checksit check-files --skip-spellcheck --ignore-warnings f1 f2 ...` (after
  `module load jaspy/3.11/v20240815`) takes ~0.3 s per file plus ~3 s start-up and reports the same errors. This is
  what `kasbex_essd.validation.run_checksit` does.
- Warnings about missing optional variables (radar calibration etc.) appear for every file, including the published
  ones, and can be ignored.

## checksit results

One file each (2026-10-15):

| File | Result |
|---|---|
| CEDA WOEST CAMRa v1.0.1 (`ncas-radar-camra-1_cao_20230609-124348_rhi_l1_v1.0.1.nc`) | compliant |
| KASBEX CAMRa v1.0.1 (`ncas-radar-camra-1_cao_20250902-120354_rhi_l1_v1.0.1.nc`) | compliant |
| CEDA CCREST-M Kepler v1.0.1 (`ncas-mobile-ka-band-radar-1_cao_20240203-120118_rhi_l1_v1.0.1.nc`) | compliant |
| KASBEX Kepler v1.0.0 (`ncas-mobile-ka-band-radar-1_cao_20250902-111721_rhi_l1_v1.0.0.nc`) | **20 errors** |

Full runs (2026-12-01): KASBEX CAMRa v1.0.1, 2,555 of 2,555 compliant. KASBEX Kepler v1.0.0, 0 of 1,539 compliant,
all with the same 20 errors. Corrected KASBEX Kepler v1.0.1, 1,479 of 1,479 compliant.

KASBEX Kepler v1.0.0 errors, all metadata:

- Global attributes missing: `instrument_manufacturer`, `instrument_model`, `instrument_serial_number`,
  `instrument_pid`, `project`, `acknowledgement`, `platform_altitude`, `project_principal_investigator_url`;
  `comment` empty.
- Global attributes with wrong values: `platform = "CAO"` (must be `cao`); `source = "NCAS Mobile Ka-band Radar unit
  1"` (must be the vocabulary term `NCAS Ka-Band Mobile Cloud Radar unit 1`).
- `latitude`, `longitude`, `altitude` are float, must be double.
- `radar_measured_transmit_power_h` has no `units` (values ~44.7, matching CCREST-M's ~43.5 dBm, so `dBm`).
- `time:long_name`, `azimuth`/`elevation` `long_name` and `standard_name`/`proposed_standard_name` are not the
  standard values (`time_since_time_reference`, `azimuth_angle_from_true_north` + `ray_azimuth_angle`,
  `elevation_angle_from_horizontal_plane` + `ray_elevation_angle`).

checksit was updated on JASMIN on 2026-11-05: new report format, and a CEDA catalogue lookup of `platform` for every
file. `kasbex_essd.validation` handles both (see the project CLAUDE.md).

## Data problems not caught by checksit

From reading all 3808 RHI files (2270 CAMRa, 1538 Kepler) for the five cases:

- **Kepler, 60 scans on 20250909 (e.g. `..._20250909-065729_rhi_l1_v1.0.0.nc`)**: elevation ~ -999 deg on every ray,
  measured azimuth 38.8 deg away from `fixed_angle`, and non-finite values in the moments. Unrecoverable; left out
  of the ESSD matching and figures, and of the corrected Kepler v1.0.1.
- **Kepler non-finite values** (`inf` in `DBZ`): the full check (2026-12-01) found them in 8 files, all among the 60
  bad-pointing scans. None remain in Kepler v1.0.1.
- **Kepler north angle and frequency**: wrong in v1.0.0, corrected in v1.0.1 (see below).
- **CAMRa**: 90 scans have fewer than 30 rays (topping out at ~6-7 deg); 38 have `fixed_angle` more than 1 deg from
  the measured azimuth; 2 scans (and 1 Kepler) span north, so a naive mean azimuth is wrong (use a circular mean).
- **Existing quirks also in the published WOEST files** (so not KASBEX-specific, but worth mentioning to Chris):
  CAMRa `pulse_width = 500` with units "seconds"; CAMRa longitude stored as 358.56 (0-360) while Kepler uses -1.44.

## What the Kepler correction does (`kasbex_essd.kepler_fix`)

1. **North angle**: azimuth, and `fixed_angle` for RHIs, + (55.62 − `revised_northangle` in `history`): +0.12° for
   IOP01–03, 0 for IOP04–05. `azimuth_correction` is set to 55.62°.
2. **Frequency**: `frequency` = c / 8.529161 mm = 35.149 GHz.
3. **Metadata**: the 20 checksit errors, with values from Chris's published CCREST-M Kepler v1.0.1 files (instrument
   details, `platform_altitude` = 83.0 m) and the KASBEX CAMRa files (project, acknowledgement, PI URL).
   latitude, longitude and altitude become double, rounded to 5 decimals (51.14471, −1.43935, 87.0, as in CCREST-M).
4. **Version and lineage**: product v1.0.0 → v1.0.1 in the file name and `product_version`; `last_revised_date`
   updated; a dated `history` line (user, host, repo commit, changes); a `comment` describing the corrections.
5. Scans with broken pointing (elevation < −90°, all 60 on 20250909) are not written.

Not changed: the 14 IOP03 Kepler scans (08:45–09:15) with one backward time step of about 0.8 s; 90 CAMRa RHIs
with fewer than 30 rays; 41 CAMRa scans with `fixed_angle` more than 1° from the measured azimuth.
`processing_software_url/version` still name kepler-radar-utils v1.0.0, which made the moments; the correction is
recorded in `history` and `comment`.

## What needs doing before deposit

1. **Agree the product version.** v1.0.1 matches CCREST-M's numbering, but if Chris later reprocesses KASBEX with
   kepler-radar-utils v1.1.0 he would also produce v1.0.1. Tell him (when possible) what v1.0.1 means here.
2. **Decide the scope**: all five IOPs (the data are usable, even if the paper describes fewer), RHIs and PPIs
   (WOEST archived both); whether to include the other KASBEX days (20250731, 20250801, 20250807). Leave out raw
   data, quicklooks, noise CSVs and command logs.
3. **Write the CEDA records** ourselves: one record per instrument, following WOEST, e.g.
   `ncas-radar-camra-1/20250731_kasbex/v1.0.1/` and `ncas-mobile-ka-band-radar-1/20250731_kasbex/v1.0.1/`, with title,
   abstract, authors, time coverage and lineage. The Kepler lineage must describe the v1.0.1 corrections and their
   evidence. Records start as preview and get a DOI on publication; ESSD needs the DOIs, so this is on the critical
   path.
4. **Matched-pairs CSV** (`camra_kepler_matches.csv`) is derived data, not L1: archive it separately (small CEDA
   dataset, or with the code on Zenodo), after rerunning the matching on Kepler v1.0.1.
5. **Tell CEDA and Chris** that the published CCREST-M and COBALT Kepler data have the same 35.5 GHz frequency error.
