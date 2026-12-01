# kasbex-essd

Processing for the KASBEX (Ka- and S-band Experiment, 2025) CAMRa/Kepler radar dataset paper in ESSD (Earth
System Science Data). Runs on JASMIN; private GitHub repo markmuetz/kasbex-essd. See README.md for usage and
`notes/ceda_archiving/README.md` for the state of getting the L1 data archived at CEDA.

## Ground rules

- **ESSD means processing, not analysis.** Keep everything simple and descriptive: scan inventory, azimuth
  coverage, scan matching, data-quality checks. No regridding, cloud-object detection, RadarNet, flow interpolation
  or science conclusions; that work lives in `~/projects/local/wescon-tools` (`ctrl/remakefiles/kasbex_dev.py`).
- **Run the code in the shared `~/projects/local/radar_env`** (uv env; kasbex-essd is an editable path dep there).
  `source ~/projects/local/radar_env/.venv/bin/activate`, then `remake run remakefiles/<file>.py ...`, `pytest`.
  To change dependencies, edit this repo's `pyproject.toml` and run `~/projects/local/radar_env/sync.sh`. There is
  no per-project env or `uv.lock` here.
- remake (the editable `~/projects/local/remake` checkout, unpinned) is the pipeline tool. Rule conventions: declare names used from
  module scope in `uses=` (modules are exempt); one input key per file (`{f'file_{i}': path ...}`), never a list
  as an input value; create output directories in the rule body.
- **cartopy >= 0.26 is required** (radar_env has it). cartopy 0.25 with PROJ >= 9.8 (pyproj 3.8) shifts anything
  transformed from PlateCarree (coastlines, gridlines) ~25 km north at UK latitudes. `tests/test_projection.py`
  guards this.
- Commit messages: short imperative summary line ending in a period, optional body.

## Data facts

- Inputs: L1 netCDF at `/gws/ssde/j25a/ncas_radar/vol2/cjw/projects/kasbex/{camra,kepler}/L1/<case>/` (produced by
  Chris Walden, NCAS). Cases: 20250819, 20250827, 20250902, 20250909, 20250911 (`config.CASES`). CAMRa RHI files
  are v1.0.1; Kepler are v1.0.0. A backup copy is in `/gws/ssde/j25b/parachute/mmuetz/data/kasbex/ncas_radar_vol2_mirror`.
- Outputs: `config.OUTDIR` = `/gws/ssde/j25b/parachute/mmuetz/data/kasbex/essd/v0.2` (bump `config.OUTPUT_VN` for
  a new version). v0.2 (2026-12-01): analysis restricted to the paper's IOP03 and IOP05 (`config.PAPER_CASES`),
  Kepler L1 v1.0.1. v0.1: all five IOPs, Kepler v1.0.0 (its numbers are in the facts note).
- `config.CASES` stays all five IOPs (`config.IOP` labels): the Kepler fix, validation and facts scripts use it.
- 60 Kepler scans on 20250909 have broken pointing data (elevation ~ -999 deg, azimuth 38.8 deg off
  `fixed_angle`, non-finite moments). They are kept in the per-scan CSVs (`bad_pointing=True`) but excluded from
  the roses and the matching.
- Scan azimuth = circular mean of the ray azimuths (3 scans cross north). Matching uses scan start time
  (`time_coverage_start`); Kepler must start 0-60 s after CAMRa with |delta azimuth| < 0.2 deg.
- Chilbolton position comes from CAMRa's WGS84 lat/lon in the files (`config.CHILBOLTON_LAT/LON`), converted with
  `ccrs.Geodetic()`. Do not reuse wescon-tools' hard-coded OSGB `CHIL_X/CHIL_Y` (~100 m off: datum error).
- Kepler L1 v1.0.0 fails NCAS-Radar compliance (20 metadata errors), its IOP01–03 azimuths are 0.12° low (north
  angle 55.5° instead of the radar's 55.62°) and its frequency is a 35.5 GHz default (really 35.149 GHz). Chris is
  unavailable, so we correct it ourselves: `scripts/fix_kepler_l1.py` (`kasbex_essd.kepler_fix`) writes Kepler L1
  v1.0.1 to `config.KEPLER_FIX_DIR`, all compliant, without the 60 bad-pointing scans (unrecoverable, as is the
  IOP04 afternoon). The analysis and validation read v1.0.1 (`config.l1_paths`, `config.archive_paths`); the fix
  script and the facts scripts read the originals (`config.l1_all_paths`). See `notes/ceda_archiving/README.md`.

## Validation

`remakefiles/data_validation.py` runs checksit from its JASMIN install (only works on JASMIN) plus simple
data-value checks, and writes `validation/validation_report.md`. checksit is called via its venv with
`check-files --skip-spellcheck --ignore-warnings`, through a small in-process cache of its `requests.get` calls
(it fetches the GitHub vocab and the CEDA catalogue platform lookup for every file). The parser expects the output
format of the JASMIN install updated on 2026-11-05 and raises if its error count disagrees with checksit's summary.
Full run done 2026-12-01: all 2,555 CAMRa L1 files are compliant; all 1,539 Kepler files fail with the same 20
metadata errors.

## Figures

PDF output, no main/figure titles, subplot titles kept (radar, case, n scans), panel letters `a)`, `b)`, ... at the
top left of each subplot (left-to-right, then top-to-bottom). Colours: CAMRa `#2a78d6` (blue), Kepler `#eb6834`
(orange); neutral grey for plots of pairs. Azimuth-rose sectors are centred on N, NE, ..., NW.
