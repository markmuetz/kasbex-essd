"""Collect per-file and per-ray metadata from every KASBEX L1 file (all scan types, both radars, all cases).

Read-only. Writes two CSVs to OUTDIR:
- l1_files.csv: one row per file (geometry, instrument parameters, Nyquist limits, versions, history fields, SNR
  masking).
- l1_rays.csv: one row per ray with two interference proxies:
  - far_snr_gt0_frac: fraction of gates in the outer 20% of range with SNR > 0 dB.
  - floor: for rays below 3 deg elevation, the noise floor of the outer half of the gates. For CAMRa this is the 10th
    percentile of SNR_H (dB); for Kepler, whose SNR is masked below about -15 dB, it is the fraction of valid gates.

Used by scripts/essd_paper_facts.py; see notes/essd_paper_data_facts.md.

Usage: python scripts/collect_l1_metadata.py OUTDIR [-j NPROC]
"""
import argparse
import re
from multiprocessing import Pool
from pathlib import Path

import netCDF4
import numpy as np
import pandas as pd

from kasbex_essd import config as conf

SCALARS = ['radar_beam_width_h', 'radar_beam_width_v', 'frequency', 'azimuth_correction', 'altitude', 'altitude_agl',
           'latitude', 'longitude']
ATTRS = ['product_version', 'processing_software_url', 'processing_software_version', 'instrument_software',
         'instrument_software_version', 'last_revised_date']


def uniq(a, fmt='{:.6g}'):
    """Up to 5 distinct values of a as a ';'-separated string."""
    a = np.unique(np.ma.compressed(np.ma.asarray(a, float)))
    return ';'.join(fmt.format(x) for x in a[:5]) + (';...' if len(a) > 5 else '')


def history_value(hist, pattern):
    m = re.search(pattern, hist)
    return float(m.group(1)) if m else np.nan


def read_file(args):
    case, radar, path = args
    f = {'case': case, 'radar': radar, 'file': path.name, 'size_mb': path.stat().st_size / 1e6,
         'scan_type': re.search(r'_(rhi|ppi|fix)_', path.name).group(1)}
    with netCDF4.Dataset(path) as ds:
        t = np.asarray(ds['time'][:], float)
        az = np.asarray(ds['azimuth'][:], float)
        el = np.asarray(ds['elevation'][:], float)
        rng = np.asarray(ds['range'][:], float)
        f.update(n_rays=len(t), n_gates=len(rng), gate_spacing=rng[1] - rng[0], range_first=rng[0],
                 range_last=rng[-1], duration=t[-1] - t[0], ray_dt=np.median(np.diff(t)) if len(t) > 1 else np.nan,
                 el_min=el.min(), el_max=el.max(), fixed_angle=float(ds['fixed_angle'][0]),
                 time_start=ds.getncattr('time_coverage_start'), time_end=ds.getncattr('time_coverage_end'))
        # Elevation rate for RHIs (rays with valid pointing only).
        good = el > -90
        if f['scan_type'] == 'rhi' and good.sum() > 2:
            dt = np.diff(t[good])
            f['el_rate'] = np.median(np.abs(np.diff(el[good]))[dt > 0] / dt[dt > 0])
        f['prt'] = uniq(ds['prt'][:])
        f['pulse_width'] = uniq(ds['pulse_width'][:])
        for v in SCALARS:
            if v in ds.variables:
                f[v] = uniq(ds[v][...])
        if 'target_scan_rate' in ds.variables:
            f['target_scan_rate'] = uniq(ds['target_scan_rate'][:])
            f['scan_rate_median'] = float(np.ma.median(ds['scan_rate'][:]))
        if 'radar_measured_transmit_power_h' in ds.variables:
            f['tx_power_h_median'] = float(np.ma.median(ds['radar_measured_transmit_power_h'][:]))
        for v in ds.variables:
            if hasattr(ds[v], 'field_limit_upper'):
                f[f'nyq_{v}'] = float(ds[v].field_limit_upper)
        for a in ATTRS:
            f[a] = ds.getncattr(a) if a in ds.ncattrs() else ''
        hist = ds.getncattr('history') if 'history' in ds.ncattrs() else ''
        f['pulse_pairs'] = history_value(hist, r'-pulse_pairs (\d+)')
        f['cmd_scan_velocity'] = history_value(hist, r'-sv ([\d.]+)')
        f['revised_northangle'] = history_value(hist, r'revised_northangle=([\d.]+)')

        snr_name, z_name = ('SNR_H', 'DBZ_H') if radar == 'camra' else ('SNR', 'DBZ')
        snr = np.ma.filled(np.ma.asarray(ds[snr_name][:], float), np.nan)
        zmask = np.ma.getmaskarray(ds[z_name][:])
        valid = ~zmask & np.isfinite(snr)
        f['dbz_masked_frac'] = zmask.mean()
        f['snr_min_where_dbz_valid'] = snr[valid].min() if valid.any() else np.nan
        if radar == 'camra':
            f['qc_dbz_good_frac'] = (np.asarray(ds['QC_DBZ_H'][:]) == 0).mean()

    n = len(rng)
    far = np.nan_to_num(snr[:, int(0.8 * n):], nan=-99) > 0
    outer = snr[:, n // 2:]
    low = (el > -1) & (el < 3)
    floor = np.full(len(t), np.nan)
    if low.any():
        if radar == 'camra':
            floor[low] = np.nanpercentile(outer[low], 10, axis=1)
        else:
            floor[low] = np.isfinite(outer[low]).mean(axis=1)
    rays = pd.DataFrame({'case': case, 'radar': radar, 'file': path.name, 'scan_type': f['scan_type'],
                         'az': az % 360, 'el': el, 'far_snr_gt0_frac': far.mean(axis=1), 'floor': floor})
    return f, rays


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('outdir', type=Path)
    parser.add_argument('-j', '--nproc', type=int, default=16)
    args = parser.parse_args()

    jobs = [(case, radar, p) for case in conf.CASES for radar in conf.RADARS for p in conf.l1_all_paths(case, radar)]
    with Pool(args.nproc) as pool:
        res = pool.map(read_file, jobs, chunksize=4)
    args.outdir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([f for f, _ in res]).to_csv(args.outdir / 'l1_files.csv', index=False)
    pd.concat([r for _, r in res], ignore_index=True).to_csv(args.outdir / 'l1_rays.csv', index=False,
                                                             float_format='%.4f')
    print(f'{len(res)} files -> {args.outdir}')


if __name__ == '__main__':
    main()
