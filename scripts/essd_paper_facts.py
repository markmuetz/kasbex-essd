"""Print the statistics behind notes/essd_paper_data_facts.md.

Read-only. Needs:
- the outputs of scripts/collect_l1_metadata.py (COLLECTED dir: l1_files.csv, l1_rays.csv);
- the analysis pipeline outputs in config.OUTDIR (scan_azimuths/*.csv, camra_kepler_matches.csv);
- the raw CAMRa files and noise CSVs under config.L1_DIR.

Usage: python scripts/essd_paper_facts.py COLLECTED
"""
import argparse
import os
from pathlib import Path

import netCDF4
import numpy as np
import pandas as pd

from kasbex_essd import config as conf

IOP = {case: f'IOP0{i + 1}' for i, case in enumerate(conf.CASES)}
pd.set_option('display.width', 250)
pd.set_option('display.max_columns', 30)


def section(title):
    print(f'\n## {title}\n')


def stats(s):
    q = s.quantile([0, .1, .25, .5, .75, .9, 1]).round(4).tolist()
    return f'n={len(s)} min={q[0]} p10={q[1]} p25={q[2]} med={q[3]} mean={s.mean():.4g} p75={q[4]} p90={q[5]} max={q[6]}'


def values(x):
    return ', '.join(f'{k}×{v}' for k, v in x.astype(str).value_counts().head(6).items())


def wrap180(a):
    return (a + 180) % 360 - 180


def layout():
    section('1. Files and sizes under L1_DIR (apparent size)')
    rows = []
    for root, _, files in os.walk(conf.L1_DIR, onerror=lambda e: print(f'  unreadable: {e.filename}')):
        for name in files:
            p = Path(root) / name
            scan = next((s for s in ['rhi', 'ppi', 'fix', 's-p'] if f'_{s}' in name), name.rsplit('.', 1)[-1])
            rows.append((str(Path(root).relative_to(conf.L1_DIR)), scan, p.stat().st_size))
    d = pd.DataFrame(rows, columns=['dir', 'scan', 'size'])
    print(d.groupby(['dir', 'scan']).agg(n=('size', 'size'), mb=('size', lambda x: round(x.sum() / 1e6)))
          .to_string())


def file_metadata(files):
    section('1/2. L1 files per IOP, radar and scan type')
    print(files.groupby(['iop', 'radar', 'scan_type']).agg(
        n=('file', 'size'), gb=('size_mb', lambda x: round(x.sum() / 1e3, 3)),
        first=('time_start', 'min'), last_end=('time_end', 'max')).to_string())

    section('2. Instrument parameters by radar and IOP (value×count)')
    cols = ['n_gates', 'gate_spacing', 'range_first', 'range_last', 'prt', 'pulse_width', 'radar_beam_width_h',
            'frequency', 'azimuth_correction', 'revised_northangle', 'altitude', 'altitude_agl', 'latitude',
            'longitude', 'target_scan_rate', 'nyq_VEL', 'nyq_VEL_H', 'nyq_VEL_HV', 'pulse_pairs',
            'cmd_scan_velocity', 'product_version', 'processing_software_url', 'instrument_software_version']
    for col in cols:
        if col not in files:
            continue
        print(f'{col}:')
        for (radar, iop), g in files.groupby(['radar', 'iop']):
            if g[col].notna().any():
                print(f'  {radar} {iop}: {values(g[col])}')

    section('2. RHI geometry and scan rate')
    rhi = files[files.scan_type == 'rhi'].copy()
    rhi['pulses_per_ray'] = (rhi.ray_dt / rhi.prt.astype(float)).round()
    for (radar, iop), g in rhi.groupby(['radar', 'iop']):
        ok = g[g.el_min > -90]
        print(f'  {radar} {iop}: rays med {g.n_rays.median():.0f}, duration med {g.duration.median():.1f} s, '
              f'ray_dt med {g.ray_dt.median():.4f} s, pulses/ray {values(g.pulses_per_ray)}, '
              f'el rate med {ok.el_rate.median():.3f} deg/s, scan_rate var med {g.scan_rate_median.median():.3f}, '
              f'el_max med {ok.el_max.median():.1f} [{ok.el_max.min():.1f}-{ok.el_max.max():.1f}]')

    section('2. SNR masking')
    for radar, g in files.groupby('radar'):
        q = np.percentile(g.snr_min_where_dbz_valid.dropna(), [0, 5, 50, 95, 100]).round(2)
        print(f'  {radar}: min SNR where DBZ valid (min, p5, med, p95, max) {q}; '
              f'DBZ masked frac med {g.dbz_masked_frac.median():.3f}'
              + (f'; QC_DBZ_H good frac med {g.qc_dbz_good_frac.median():.3f}' if radar == 'camra' else '')
              + (f'; tx power med {g.tx_power_h_median.median():.4g}' if radar == 'kepler' else ''))

    section('6. Processing dates (last_revised_date)')
    print(files.groupby(['radar', 'iop']).last_revised_date.agg(['min', 'max']).to_string())


def camra_raw_and_noise():
    section('2. CAMRa raw calibration constants (every 20th raw RHI per day)')
    attrs = ['radar_constant', 'receiver_gain', 'cable_losses', 'extra_attenuation', 'pulses_per_ray',
             'ADC_bits_per_sample', 'scan_velocity']
    rows = []
    for case in conf.CASES:
        for p in sorted((conf.L1_DIR / 'camra' / 'raw' / case).glob('*_rhi-raw.nc'))[::20]:
            with netCDF4.Dataset(p) as ds:
                r = {'case': case, **{a: ds.getncattr(a) for a in attrs}}
                for v in ['frequency', 'prf', 'beamwidthH', 'beamwidthV', 'antenna_diameter', 'pulse_period',
                          'transmit_power', 'height']:
                    r[v] = float(ds[v][...])
                r['ZED_H_cal'] = ds['ZED_H'].applied_calibration_offset
                r['ZDR_cal'] = ds['ZDR'].applied_calibration_offset
                r['VEL_H_fold'] = ds['VEL_H'].folding_velocity
                r['VEL_HV_fold'] = ds['VEL_HV'].folding_velocity
                rows.append(r)
    raw = pd.DataFrame(rows)
    for col in raw.columns[1:]:
        print(f'  {col}: ' + ' | '.join(f'{c}: {values(g[col])}' for c, g in raw.groupby('case')))
    print(f'  raw days present: {sorted({r["case"] for r in rows})}')

    section('2. CAMRa noise CSVs (median per IOP)')
    for case in conf.CASES:
        d = pd.read_csv(conf.L1_DIR / 'camra' / 'L1' / case / f'camra_noise_{case}.csv', na_values='--')
        med = d[['noiseh', 'noisev', 'noisex']].median().round(2).to_dict()
        print(f'  {IOP[case]}: {len(d)} rows, median {med}, noiseh p5-p95 {d.noiseh.quantile([.05, .95]).round(2).tolist()}')


def scans_and_matches(scans, matches):
    section('3. RHIs per IOP and radar (first/last start, last end, bad pointing)')
    for (case, radar), g in scans.groupby(['case', 'radar']):
        ok = g[~g.bad_pointing]
        gap = (ok.t.values[1:] - ok.te.values[:-1]) / np.timedelta64(1, 'm')
        gaps = '; '.join(f'{pd.Timestamp(ok.te.values[i]):%H:%M}-{pd.Timestamp(ok.t.values[i + 1]):%H:%M} '
                         f'({gap[i]:.0f} min)' for i in np.where(gap > 10)[0])
        print(f'  {IOP[case]} {radar}: {len(g)} RHIs ({g.bad_pointing.sum()} bad pointing), '
              f'{g.t.min():%H:%M:%S} - {g.t.max():%H:%M:%S} (end {g.te.max():%H:%M:%S}), '
              f'first good {ok.t.min():%H:%M:%S}; gaps > 10 min: {gaps or "none"}')
    for case, g in matches.groupby('case'):
        print(f'  {IOP[case]} matched pairs: {len(g)}, CAMRa start {g.cam_time.min():%H:%M:%S} - '
              f'{g.cam_time.max():%H:%M:%S}')

    section('4. Matching: time lag (Kepler start - CAMRa start, s) and azimuth difference (deg)')
    print(f'  all lag: {stats(matches.time_lag_s)}')
    print(f'  all daz: {stats(matches.azimuth_diff_deg)}')
    for iop, g in matches.groupby('iop'):
        print(f'  {iop} lag: {stats(g.time_lag_s)}')
        print(f'  {iop} daz: {stats(g.azimuth_diff_deg)}')
    print(f'  lag histogram, 5 s bins 0-60: {np.histogram(matches.time_lag_s, np.arange(0, 61, 5))[0].tolist()}')
    print(f'  daz histogram, 0.02 deg bins -0.2-0.2: '
          f'{np.histogram(matches.azimuth_diff_deg, np.arange(-0.2, 0.2001, 0.02))[0].tolist()}')

    # Lag measured at scan mid-points and ends.
    s = scans.set_index('file')
    cs, ce = s.loc[matches.cam_file, 't'].values, s.loc[matches.cam_file, 'te'].values
    ks, ke = s.loc[matches.kep_file, 't'].values, s.loc[matches.kep_file, 'te'].values
    sec = np.timedelta64(1, 's')
    m = matches.assign(mid=((ks + (ke - ks) / 2) - (cs + (ce - cs) / 2)) / sec, end=(ke - ce) / sec,
                       cam_dur=(ce - cs) / sec, kep_dur=(ke - ks) / sec)
    print('  medians of lag at start/mid/end and scan durations:')
    print(m.groupby('iop')[['time_lag_s', 'mid', 'end', 'cam_dur', 'kep_dur']].median().round(1).to_string())
    for col in ['time_lag_s', 'end']:
        print(f'  fraction of pairs with {col} in 35-40 s: {m[col].between(35, 40).mean():.3f}')

    # Candidates per CAMRa scan, and the azimuth difference with a wider (2 deg) window.
    good = scans[~scans.bad_pointing]
    ncand, wide = [], []
    for case in conf.CASES:
        cam = good[(good.case == case) & (good.radar == 'camra')]
        kep = good[(good.case == case) & (good.radar == 'kepler')]
        for _, r in cam.iterrows():
            lag = (kep.t - r.t).dt.total_seconds().values
            daz = wrap180(kep.azimuth.values - r.azimuth)
            in_time = (lag > 0) & (lag < 60)
            ncand.append((IOP[case], (in_time & (np.abs(daz) < 0.2)).sum()))
            wide += list(daz[in_time & (np.abs(daz) < 2)])
    nc = pd.DataFrame(ncand, columns=['iop', 'n'])
    print(f'  Kepler candidates per CAMRa scan: {nc.n.value_counts().sort_index().to_dict()}')
    print('  CAMRa scans without a match: '
          + ', '.join(f'{iop} {(g.n == 0).sum()}/{len(g)}' for iop, g in nc.groupby('iop')))
    print(f'  daz with |daz| < 2 deg window: {stats(pd.Series(wide))}')

    section('5c. Possible skipped RHIs (gap and azimuth step both ~2x the local cadence and step)')
    for (case, radar), g in good.groupby(['case', 'radar']):
        g = g.reset_index(drop=True)
        dt = g.t.diff().dt.total_seconds().values
        step = np.abs(wrap180(g.azimuth.diff().values))
        for i in range(3, len(g) - 3):
            nb = [i - 2, i - 1, i + 1, i + 2]
            cadence, local_step = np.median(dt[nb]), np.median(step[nb])
            if local_step >= 0.2 and 1.6 < dt[i] / cadence < 2.6 and 1.6 < step[i] / local_step < 2.4:
                print(f'  {IOP[case]} {radar}: {g.t[i - 1]:%H:%M:%S} {g.azimuth[i - 1]:.2f} -> '
                      f'{g.t[i]:%H:%M:%S} {g.azimuth[i]:.2f} (gap {dt[i]:.0f} s, cadence {cadence:.0f} s, '
                      f'step {local_step:.2f} deg)')

    section('5f. Example case: CAMRa 2025-09-11 13:18')
    print(matches[matches.cam_time.dt.strftime('%Y%m%d %H:%M') == '20250911 13:18'].to_string())


def interference(rays):
    section('5e. Interference proxies')
    rays = rays[np.isfinite(rays.az) & (rays.el > -90)]
    # Far gates above any weather: CAMRa el >= 10 deg beyond 160 km (> ~28 km), Kepler el >= 30 deg beyond 30 km.
    for radar, elmin in [('camra', 10), ('kepler', 30)]:
        g = rays[(rays.radar == radar) & (rays.scan_type == 'rhi') & (rays.el >= elmin)]
        hot = g[g.far_snr_gt0_frac > 0.05]
        print(f'  {radar} RHI rays with el >= {elmin}: {len(g)}; with > 5% of far gates at SNR > 0 dB: {len(hot)} '
              f'{hot.case.value_counts().to_dict()}')

    low = rays[rays.floor.notna()].assign(b=lambda d: (d.az // 2 * 2).astype(int))
    print('\n  Low-elevation noise floor by 2-deg azimuth bin and case, 200-270 deg '
          '(CAMRa: p90 of 10th-pct SNR_H, dB; Kepler: median valid fraction):')
    for radar, agg in [('camra', lambda x: x.quantile(.9)), ('kepler', 'median')]:
        g = low[low.radar == radar]
        t = g.pivot_table(index='b', columns='case', values='floor', aggfunc=agg).round(2)
        print(f'  {radar} (all azimuths: {g.groupby("case").floor.agg(agg).round(2).to_dict()})')
        print(t.loc[200:270].to_string())
    c = low[(low.radar == 'camra') & (low.floor > -12) & low.az.between(220, 240)]
    print(f'\n  CAMRa rays at 220-240 deg with floor > -12 dB, by case: {c.case.value_counts().to_dict()}; '
          f'times {c.file.str[23:38].min()} - {c.file.str[23:38].max()}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('collected', type=Path)
    args = parser.parse_args()

    files = pd.read_csv(args.collected / 'l1_files.csv', dtype={'case': str})
    files['iop'] = files.case.map(IOP)
    rays = pd.read_csv(args.collected / 'l1_rays.csv', dtype={'case': str})
    scans = pd.concat(pd.read_csv(p, dtype={'case': str}) for p in sorted((conf.OUTDIR / 'scan_azimuths').glob('*.csv')))
    scans['t'] = pd.to_datetime(scans.time_start).dt.tz_localize(None)
    scans['te'] = pd.to_datetime(scans.time_end).dt.tz_localize(None)
    scans = scans.sort_values(['radar', 'case', 't'])
    matches = pd.read_csv(conf.OUTDIR / 'camra_kepler_matches' / 'camra_kepler_matches.csv', dtype={'case': str})
    matches['iop'] = matches.case.map(IOP)
    matches['cam_time'] = pd.to_datetime(matches.cam_time).dt.tz_localize(None)

    layout()
    file_metadata(files)
    camra_raw_and_noise()
    scans_and_matches(scans, matches)
    interference(rays)


if __name__ == '__main__':
    main()
