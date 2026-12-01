"""Write corrected Kepler L1 files (north angle, frequency, NCAS-Radar metadata) for all cases.

Usage: python scripts/fix_kepler_l1.py [-j NPROC] [--case YYYYMMDD ...]

Reads every Kepler L1 v1.0.0 file (RHI and PPI) for the cases in config.CASES, leaves out the scans with broken
pointing, and writes corrected copies to config.KEPLER_FIX_DIR/<case>/, plus manifest.csv listing what was written
or skipped. See kasbex_essd.kepler_fix for the changes and the evidence for them. Existing outputs are overwritten.
"""
import argparse
import subprocess
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

from kasbex_essd import config as conf
from kasbex_essd import kepler_fix

REPO = Path(__file__).resolve().parents[1]


def repo_version():
    out = subprocess.run(['git', '-C', str(REPO), 'describe', '--always', '--dirty'], capture_output=True, text=True)
    return out.stdout.strip() or 'unknown'


def process(args):
    case, src, version = args
    if kepler_fix.is_bad_pointing(src):
        return {'case': case, 'src': str(src), 'dst': '', 'status': 'skipped: bad pointing'}
    dst = conf.KEPLER_FIX_DIR / case / kepler_fix.output_name(src)
    info = kepler_fix.fix_file(src, dst, repo_version=version)
    return {'case': case, **info, 'status': 'written'}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('-j', '--nproc', type=int, default=8)
    parser.add_argument('--case', nargs='+', default=conf.CASES)
    args = parser.parse_args()

    version = repo_version()
    if version.endswith('-dirty'):
        print(f'warning: repo has uncommitted changes ({version}); the history attribute will record this')
    jobs = []
    for case in args.case:
        (conf.KEPLER_FIX_DIR / case).mkdir(parents=True, exist_ok=True)
        jobs += [(case, src, version) for src in conf.l1_all_paths(case, 'kepler')]
    with Pool(args.nproc) as pool:
        rows = pool.map(process, jobs, chunksize=4)
    manifest = pd.DataFrame(rows)
    manifest.to_csv(conf.KEPLER_FIX_DIR / 'manifest.csv', index=False)
    print(manifest.groupby(['case', 'status']).size().to_string())


if __name__ == '__main__':
    main()
