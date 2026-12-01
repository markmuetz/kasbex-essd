"""Validation of the KASBEX L1 files: NCAS-Radar compliance (checksit) and simple data-value checks."""
import re
import shlex
import subprocess
from pathlib import Path

import netCDF4
import numpy as np

# checksit (https://github.com/cedadev/checksit) as installed on JASMIN. Calling its venv directly (with the jaspy
# module for udunits) instead of the /apps/jasmin/community/checksit/checksit wrapper lets one process check many
# files; --skip-spellcheck makes it ~20x faster and only affects the "did you mean ..." hints in warnings.
CHECKSIT_SETUP = ('module load jaspy/3.11/v20240815 >/dev/null 2>&1; '
                  'source /apps/jasmin/community/checksit/src/checksit/venv/bin/activate')
CHECKSIT_BATCH = 100

# checksit downloads the NCAS platform vocab from GitHub (two requests) for every file it checks, so a full run made
# thousands of requests and failed when GitHub stopped answering. This runs the unmodified checksit CLI, but
# remembers each successful GET for the life of the process, so a batch makes 2 requests instead of ~200.
CHECKSIT_CACHED_CLI = """
import sys, requests
_get, _cache = requests.get, {}
def get(url, *args, **kwargs):
    if args or kwargs:
        return _get(url, *args, **kwargs)
    if url not in _cache:
        resp = _get(url)
        if not resp.ok:
            return resp
        _cache[url] = resp
    return _cache[url]
requests.get = get
from checksit.cli import main
sys.argv[0] = 'checksit'
sys.exit(main())
"""

# Data-value thresholds.
MIN_RAYS = 30
MAX_FIXED_ANGLE_DIFF_DEG = 1.0


def run_checksit(paths):
    """Run checksit (errors only) on paths; return one dict per file with status and error messages."""
    results = []
    for i in range(0, len(paths), CHECKSIT_BATCH):
        batch = [str(p) for p in paths[i:i + CHECKSIT_BATCH]]
        cmd = (f'{CHECKSIT_SETUP}; python -c {shlex.quote(CHECKSIT_CACHED_CLI)} '
               'check-files --skip-spellcheck --ignore-warnings ' + ' '.join(batch))
        proc = subprocess.run(['bash', '-lc', cmd], capture_output=True, text=True)
        parsed = parse_checksit_output(proc.stdout)
        missing = set(batch) - set(parsed)
        if missing:
            raise RuntimeError(f'checksit gave no result for {len(missing)} file(s), e.g. {sorted(missing)[0]}\n'
                               f'stdout tail:\n{proc.stdout[-2000:]}\nstderr tail:\n{proc.stderr[-2000:]}')
        results.extend(parsed[p] for p in batch)
    return results


def parse_checksit_output(stdout):
    """Parse checksit's report (format of the JASMIN install from 2026-11-05) into {path: {file, status, n_errors, errors}}.

    Each file's report starts with "Checking file <path>" and has a summary line "N errors found". A failing file is
    followed by an "Errors:" section, grouped by target (unindented line) and category ("  • Value Mismatch:"), with
    one "    - [name] message" line per error.
    """
    results = {}
    for block in re.split(r'^Checking file ', stdout, flags=re.M)[1:]:
        path = block.splitlines()[0].strip()
        n_found = re.search(r'^\s*(\d+) errors found', block, flags=re.M)
        errors = []
        if 'Errors:' in block:
            group = category = ''
            for line in block.split('Errors:', 1)[1].splitlines():
                if not line.strip():
                    continue
                if not line[0].isspace():
                    group = line.strip()
                elif (m := re.match(r'^\s*\u2022 (.*):$', line)):
                    category = m.group(1)
                elif (m := re.match(r'^\s*- (.*)$', line)):
                    errors.append(f'{group}: {category}: {m.group(1).strip()}')
        if 'File is compliant' in block:
            status = 'compliant'
        elif 'File is not compliant' in block:
            status = 'failed'
        else:
            status = 'unknown'
        if n_found and int(n_found.group(1)) != len(errors):
            raise ValueError(f'{path}: checksit reports {n_found.group(1)} errors but {len(errors)} were parsed')
        results[path] = {'file': Path(path).name, 'status': status, 'n_errors': len(errors),
                         'errors': ' || '.join(shorten_error(e) for e in errors)}
    return results


def shorten_error(msg):
    """Trim checksit's very long vocab lists so messages can be counted and read."""
    msg = re.sub(r"not in vocab options: `?\[.*?\]`?", 'not in vocab options', msg)
    return re.sub(r" \(using:? [^)]*\)", '', msg)


def circular_mean_deg(angles):
    rad = np.radians(angles)
    return np.degrees(np.arctan2(np.sin(rad).mean(), np.cos(rad).mean())) % 360


def check_values(path):
    """Simple data-value checks for one L1 file (things checksit does not look at)."""
    path = Path(path)
    # e.g. ncas-radar-camra-1_cao_20250902-120354_rhi_l1_v1.0.1.nc
    m = re.match(r'(?P<instrument>.+?)_(?P<platform>[^_]+)_(?P<time>\d{8}-\d{6})_(?P<scan>[a-z]+)_l1_(?P<vn>v[\d.]+)\.nc$',
                 path.name)
    with netCDF4.Dataset(path) as ds:
        time = np.asarray(ds['time'][:], float)
        az = np.asarray(ds['azimuth'][:], float)
        el = np.asarray(ds['elevation'][:], float)
        az_mean = circular_mean_deg(az)
        fixed = float(ds['fixed_angle'][0])
        scan_mode = ds['sweep_mode'][0].tobytes().decode().strip('\x00 ').lower()
        # For RHIs fixed_angle is the azimuth; for PPIs it is the elevation.
        if 'rhi' in scan_mode:
            fixed_diff = (fixed - az_mean + 180) % 360 - 180
        else:
            fixed_diff = fixed - np.median(el)
        fields = [f.strip() for f in ds.getncattr('field_names').split(',') if not f.strip().startswith('QC_')]
        n_nonfinite = 0
        for f in fields:
            a = ds[f][:]
            n_nonfinite += int((~np.isfinite(np.ma.filled(a.astype(float), 0.0))).sum())
        coverage_start = ds.getncattr('time_coverage_start')
        product_version = ds.getncattr('product_version')

    issues = []
    if m is None:
        issues.append('unexpected file name')
    else:
        if coverage_start.replace('-', '').replace(':', '').replace('T', '-')[:15] != m['time']:
            issues.append('file name time != time_coverage_start')
        if m['vn'] != product_version:
            issues.append('file name version != product_version')
    if (el < -90).any():
        issues.append('bad pointing (elevation < -90 deg)')
    if abs(fixed_diff) > MAX_FIXED_ANGLE_DIFF_DEG:
        issues.append(f'|fixed_angle - measured angle| > {MAX_FIXED_ANGLE_DIFF_DEG} deg')
    if len(time) < MIN_RAYS:
        issues.append(f'fewer than {MIN_RAYS} rays')
    if np.any(np.diff(time) < 0):
        issues.append('time not monotonic')
    if n_nonfinite:
        issues.append('non-finite (inf/nan) values in moment fields')

    return {
        'file': path.name,
        'scan_mode': scan_mode,
        'n_rays': len(time),
        'elevation_min': round(float(el.min()), 3),
        'elevation_max': round(float(el.max()), 3),
        'azimuth_mean': round(float(az_mean), 4),
        'fixed_angle': round(fixed, 4),
        'fixed_angle_diff': round(float(fixed_diff), 4),
        'n_nonfinite': n_nonfinite,
        'issues': ' || '.join(issues),
    }
