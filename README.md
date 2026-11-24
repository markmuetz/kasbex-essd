# kasbex-essd

Processing for the KASBEX (Ka- and S-band Experiment, 2025) dataset paper in ESSD: scan inventory, azimuth
coverage, a map of the CAMRa and Kepler maximum ranges, and matching of near-simultaneous CAMRa/Kepler RHI scans.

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
remake run remakefiles/data_validation.py -E multiproc -j 10      # validate the L1 files (JASMIN only)
python scripts/kasbex_input_summary.py -o kasbex_input_summary.md # summarise the input files
pytest                                                            # run the tests
```

remake only reruns tasks whose inputs or code have changed.

## Outputs

Written to `config.OUTDIR`:

- `scan_azimuths/scan_azimuths_<case>_<radar>.csv`: one row per RHI scan (times, mean azimuth, elevation range,
  bad-pointing flag).
- `camra_kepler_matches/camra_kepler_matches.csv` and `..._README.txt`: matched CAMRa/Kepler scan pairs.
- `azimuth_roses_all.pdf`, `azimuth_roses_by_case.pdf`, `radar_max_range_map.pdf`,
  `camra_kepler_time_lag_hist.pdf`: figures.
