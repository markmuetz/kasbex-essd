# kasbex-essd

Processing for the KASBEX (Ka- and S-band Experiment, 2025) dataset paper in ESSD: scan inventory, azimuth
coverage, a map of the CAMRa and Kepler maximum ranges, matching of near-simultaneous CAMRa/Kepler RHI scans, and
figures of the matched scans. It also corrects the Kepler L1 files (`scripts/fix_kepler_l1.py`) and validates the
files to be archived at CEDA (`remakefiles/data_validation.py`). The analysis uses the two IOPs the paper describes,
IOP03 (2025-09-02) and IOP05 (2025-09-11), with CAMRa L1 v1.0.1 and the corrected Kepler L1 v1.0.1.

The pipeline is a [remake](https://github.com/markmuetz/remake) file, `remakefiles/kasbex_essd_analysis.py`. It
reads the CAMRa/Kepler RHI L1 files on JASMIN; input and output paths are set in `src/kasbex_essd/config.py`.

## Running

The code runs in the shared radar_env uv environment (`~/projects/local/radar_env`), where this repo is installed
as an editable package alongside [remake](https://github.com/markmuetz/remake). To add a dependency, edit
`pyproject.toml` here and run `~/projects/local/radar_env/sync.sh`. From the repository root:

```bash
source ~/projects/local/radar_env/.venv/bin/activate
remake run remakefiles/kasbex_essd_analysis.py --dry-run          # show what would run
remake run remakefiles/kasbex_essd_analysis.py -E multiproc -j 10 # run, using 10 processes
python scripts/fix_kepler_l1.py -j 8                              # write the corrected Kepler L1 v1.0.1 (run first)
remake run remakefiles/data_validation.py -E multiproc -j 10      # validate the L1 files (JASMIN only)
python scripts/kasbex_input_summary.py -o kasbex_input_summary.md # summarise the input files
pytest                                                            # run the tests
```

remake only reruns tasks whose inputs or rule code have changed. It does not track code in `src/kasbex_essd` or
missing outputs: after changing a module, delete the affected outputs and run with `--check-outputs`.

## Outputs

Written to `config.OUTDIR`:

- `scan_azimuths/scan_azimuths_<case>_<radar>.csv`: one row per RHI scan (times, mean azimuth, elevation range,
  bad-pointing flag).
- `camra_kepler_matches/camra_kepler_matches.csv` and `..._README.txt`: matched CAMRa/Kepler scan pairs.
- `azimuth_roses_all.pdf`, `azimuth_roses_by_case.pdf`: RHI counts per 45° sector, both IOPs and per IOP.
- `radar_max_range_map.pdf`: CAMRa and Kepler maximum ranges around Chilbolton.
- `camra_kepler_time_lag_hist.pdf`: Kepler minus CAMRa scan start time of the matched pairs, by IOP.
- `camra_kepler_azimuth_difference.pdf`: Kepler minus CAMRa scan azimuth of the matched pairs, by IOP.
- `scan_timeline.pdf`: scan azimuths against time, and scans and matched pairs per 15 min, per IOP.
- `quicklooks/quicklook_{example,convective}_pair.pdf`: reflectivity, SNR, velocity and spectrum width of two matched
  pairs (`config.QUICKLOOK_PAIRS`); `quicklooks/convective_candidates_<case>.csv`: echo tops of every pair.
- `reflectivity_comparison_convective_pair.pdf`: CAMRa and Kepler reflectivity of the convective pair.
- `validation/`: checksit and data-value results and `validation_report.md`.
