# Getting the KASBEX CAMRa/Kepler L1 data ready for CEDA

Findings from 2026-10-15. The ESSD paper needs the CAMRa and Kepler L1 data archived at CEDA with DOIs.

## Summary

- **CAMRa L1 (v1.0.1)**: already compliant with the NCAS-Radar data standard (checked with checksit on a sample
  file). Same processing chain and format as the published WOEST CAMRa dataset.
- **Kepler L1 (v1.0.0)**: fails checksit with 20 metadata errors. The CCREST-M Kepler data, processed with
  kepler-radar-utils v1.1.0 (product v1.0.1), pass. **Preferred fix: ask Chris Walden to reprocess KASBEX Kepler with
  v1.1.0.** A scripted metadata patch works (prototype here) but is a fallback only.
- **Data problems checksit does not catch**: 60 Kepler scans on 20250909 have broken pointing data. These need
  reprocessing from raw or excluding.
- `remakefiles/data_validation.py` runs checksit plus simple data-value checks on every L1 file and writes a report.
  It has only been tested on single files so far.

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

## checksit results (one file each)

| File | Result |
|---|---|
| CEDA WOEST CAMRa v1.0.1 (`ncas-radar-camra-1_cao_20230609-124348_rhi_l1_v1.0.1.nc`) | compliant |
| KASBEX CAMRa v1.0.1 (`ncas-radar-camra-1_cao_20250902-120354_rhi_l1_v1.0.1.nc`) | compliant |
| CEDA CCREST-M Kepler v1.0.1 (`ncas-mobile-ka-band-radar-1_cao_20240203-120118_rhi_l1_v1.0.1.nc`) | compliant |
| KASBEX Kepler v1.0.0 (`ncas-mobile-ka-band-radar-1_cao_20250902-111721_rhi_l1_v1.0.0.nc`) | **20 errors** |

KASBEX Kepler errors, all metadata:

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

## Data problems not caught by checksit

From reading all 3808 RHI files (2270 CAMRa, 1538 Kepler) for the five cases:

- **Kepler, 60 scans on 20250909 (e.g. `..._20250909-065729_rhi_l1_v1.0.0.nc`)**: elevation ~ -999 deg on every ray,
  measured azimuth 38.8 deg away from `fixed_angle`, and non-finite values in the moments. Needs reprocessing from
  raw, or excluding (currently excluded from the ESSD matching and figures).
- **Kepler `DBZ`** contains `inf` values in some files (seen when sampling every 10th file).
- **Kepler north angle** is inconsistent: `azimuth_correction = 55.9` vs `revised_northangle=55.5` / `55.62` in
  `history`.
- **CAMRa**: 90 scans have fewer than 30 rays (topping out at ~6-7 deg); 38 have `fixed_angle` more than 1 deg from
  the measured azimuth; 2 scans (and 1 Kepler) span north, so a naive mean azimuth is wrong (use a circular mean).
- **Existing quirks also in the published WOEST files** (so not KASBEX-specific, but worth mentioning to Chris):
  CAMRa `pulse_width = 500` with units "seconds"; CAMRa longitude stored as 358.56 (0-360) while Kepler uses -1.44.

## What needs doing before deposit

1. **Reprocess Kepler** with kepler-radar-utils >= v1.1.0 (product v1.0.1), as for CCREST-M. Should clear all 20
   checksit errors; check it also fixes or flags the bad-pointing scans and the `inf` values, and settles the north
   angle.
2. **Run `remakefiles/data_validation.py`** on everything to be archived and fix whatever it reports
   (`uv run remake run remakefiles/data_validation.py -E multiproc -j 10`; JASMIN only, < 1 h).
3. **Decide the scope**: RHIs and PPIs (WOEST archived both); whether to include the other KASBEX days
   (20250731, 20250801, 20250807). Leave out raw data, quicklooks, noise CSVs and command logs.
4. **Deposit**: one CEDA record per instrument, following WOEST, e.g.
   `ncas-radar-camra-1/20250731_kasbex/v1.0.1/` and `ncas-mobile-ka-band-radar-1/20250731_kasbex/v1.0.1/`. CEDA needs
   title, abstract, authors, time coverage and lineage; the licence (OGL v3) is already in the files. Records start as
   preview and get a DOI on publication. ESSD needs the DOIs, so this is on the critical path. Chris has done this for
   WOEST and CCREST-M, so the practical route is to ask him.
5. **Matched-pairs CSV** (`camra_kepler_matches.csv` from `kasbex_essd_analysis.py`) is derived data, not L1. Archive
   it separately (small CEDA dataset, or with the code on Zenodo) rather than in the radar records.

## Fallback: patching the Kepler metadata

`patch_kepler_prototype.py` adds/fixes the attributes listed above and rewrites latitude/longitude/altitude as
double. Tested on one file: the output passes checksit and every variable's values are identical to the input. To
use it for real it must also:

- bump the product version (file name and `product_version`), agreeing the number with Chris so it does not clash
  with his own versions;
- append a dated processing step to `history`;
- leave out or separately handle the 60 bad-pointing scans.

Limits: the float latitude/longitude keep their float rounding when cast to double (51.144710540771484, not 51.14471);
any non-metadata changes in kepler-radar-utils v1.1.0 are not reproduced; and the data lineage becomes harder to
describe in the CEDA record. Reprocessing is better.
