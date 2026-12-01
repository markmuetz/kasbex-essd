"""KASBEX (2025) CAMRa/Kepler processing for the ESSD paper: scan inventory, azimuth roses, a map of the radars'
ranges, CAMRa/Kepler scan matching, and figures of the matched scans.

Uses the IOPs the paper describes (config.PAPER_CASES: IOP03 and IOP05), CAMRa L1 v1.0.1 and the corrected Kepler L1
v1.0.1 (config.l1_paths; see kasbex_essd.kepler_fix).

Azimuth roses are like wind roses, but each of 8 sectors (45 deg wide, centred on N, NE, ..., NW, so N covers
337.5-22.5 deg) shows the number of RHI scans whose mean azimuth falls in it. Bar length is the count, on a radial
scale shared by all panels of a figure so that panels can be compared.

* extract_scan_azimuths reads every L1 RHI file once and writes one CSV per case/radar (a row per scan).
* plot_azimuth_roses_all: CAMRa and Kepler, both IOPs (2 panels).
* plot_azimuth_roses_by_case: CAMRa and Kepler for each IOP (2 x 2 panels).
* plot_radar_range_map: OSGB map centred on Chilbolton with the CAMRa and Kepler maximum ranges.
* match_camra_kepler_scans: pairs CAMRa and Kepler scans (find_matches, from wescon-tools' kasbex_dev.py), using
  each scan's start time and circular-mean azimuth from the CSVs. Writes one CSV of matched pairs for all cases
  plus a README describing it.
* plot_time_lag_histogram: histogram of CAMRa-to-Kepler start-time delays for the matched pairs, by IOP.
* plot_azimuth_difference: Kepler minus CAMRa scan azimuth of the matched pairs, by IOP.
* plot_scan_timeline: scan azimuths against time, and scans and matched pairs per 15 min, for each IOP.
* rank_convective_pairs: echo tops of every matched pair within 36 km, to choose a convective case.
* plot_quicklook: reflectivity, SNR, radial velocity and spectrum width of a matched pair (config.QUICKLOOK_PAIRS).
* plot_reflectivity_comparison: CAMRa and Kepler reflectivity side by side for the convective pair.

Scans whose pointing data are broken (elevation < -90 deg) are kept in the CSVs (bad_pointing=True) but left out of
the roses and the matching. Kepler v1.0.1 has none: the 60 such scans (IOP04) were not carried over.
"""
import string
from pathlib import Path

import cartopy.crs as ccrs
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
import pandas as pd
from matplotlib.patches import Circle
from matplotlib.ticker import MaxNLocator

from remake import Remake, rule
from kasbex_essd import config as conf
from kasbex_essd import rhi
from kasbex_essd.custom_osgb import CustomOSGB

slurm_config = {'account': 'afesp', 'partition': 'standard', 'qos': 'standard', 'mem': 16000}
rmk = Remake(config=dict(slurm=slurm_config))

OUTDIR = conf.OUTDIR
RADARS = conf.RADARS
RADAR_LABELS = conf.RADAR_LABELS
CASES = conf.PAPER_CASES
IOP = conf.IOP
# Categorical slots 1 and 2 of the dataviz reference palette.
RADAR_COLORS = {'camra': '#2a78d6', 'kepler': '#eb6834'}
SECTOR_WIDTH = 45
SECTOR_CENTRES = np.arange(0, 360, SECTOR_WIDTH)
SECTOR_NAMES = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
# Maximum range (m). CAMRa's last range gate is centred at 199.0 km, shown as 200 km; Kepler's at 38.4 km.
MAX_RANGE = {'camra': 200e3, 'kepler': 38.4e3}
# Map half-width around Chilbolton (OSGB m).
MAP_HALFWIDTH = 230e3


def circular_mean_deg(angles):
    """Mean of angles in degrees, in [0, 360), handling wrap-around through north."""
    rad = np.radians(angles)
    return np.degrees(np.arctan2(np.sin(rad).mean(), np.cos(rad).mean())) % 360


def extract_scan_azimuths_inputs(case, radar):
    # One key per file: remake input values must be single paths.
    return {f'scan_{i}': path for i, path in enumerate(conf.l1_paths(case, radar))}


@rule(
    inputs=extract_scan_azimuths_inputs,
    outputs={'csv': str(OUTDIR / 'scan_azimuths' / 'scan_azimuths_{case}_{radar}.csv')},
    matrix={'case': CASES, 'radar': RADARS},
    uses={'circular_mean_deg': circular_mean_deg},
)
def extract_scan_azimuths(inputs, outputs, case, radar):
    rows = []
    for path in inputs.values():
        with netCDF4.Dataset(path) as ds:
            azimuth = np.asarray(ds['azimuth'][:], float)
            elevation = np.asarray(ds['elevation'][:], float)
            rows.append({
                'case': case,
                'radar': radar,
                'file': Path(path).name,
                'time_start': ds.getncattr('time_coverage_start'),
                'time_end': ds.getncattr('time_coverage_end'),
                # Round to the CSV precision before wrapping, so e.g. 359.99999 is written as 0, not 360.
                'azimuth': round(circular_mean_deg(azimuth), 4) % 360,
                'fixed_angle': float(ds['fixed_angle'][0]),
                'n_rays': len(azimuth),
                'elevation_min': elevation.min(),
                'elevation_max': elevation.max(),
                'range_max': float(ds['range'][-1]),
                'bad_pointing': bool((elevation < -90).any()),
            })
    Path(outputs['csv']).parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(outputs['csv'], index=False, float_format='%.4f')


def scan_csvs():
    return {f'{case}_{radar}': str(extract_scan_azimuths.outputs['csv']).format(case=case, radar=radar)
            for case in CASES for radar in RADARS}


def load_scans(inputs):
    return pd.concat([pd.read_csv(path, dtype={'case': str}) for path in inputs.values()], ignore_index=True)


def sector_counts(df):
    # Shift by half a sector so that sector i is centred on SECTOR_CENTRES[i] (N covers 337.5-22.5 deg).
    shifted = (df.azimuth.values + SECTOR_WIDTH / 2) % 360
    return np.histogram(shifted, bins=np.arange(0, 361, SECTOR_WIDTH))[0]


def plot_rose(ax, df, radar, rmax, rticks, title, panel_label):
    """Draw one radar's azimuth rose on a polar axis (north up, clockwise), labelled e.g. 'a)' at top left."""
    good = df[~df.bad_pointing]
    ax.set_theta_zero_location('N')
    ax.set_theta_direction(-1)
    ax.bar(np.radians(SECTOR_CENTRES), sector_counts(good), width=np.radians(SECTOR_WIDTH),
           color=RADAR_COLORS[radar], edgecolor='white', linewidth=1.5, zorder=3)
    ax.set_xticks(np.radians(SECTOR_CENTRES), SECTOR_NAMES, fontsize=8)
    ax.tick_params(axis='x', pad=0)
    ax.set_ylim(0, rmax)
    ax.set_yticks(rticks, [f'{t:g}' for t in rticks], fontsize=7, color='0.35')
    # Count labels along the gap between the N and NE bars.
    ax.set_rlabel_position(SECTOR_WIDTH / 2)
    for label in ax.get_yticklabels():
        label.set(zorder=4, bbox=dict(facecolor='white', edgecolor='none', alpha=0.7, pad=0.5))
    ax.grid(color='0.85', linewidth=0.6)
    ax.set_axisbelow(True)
    n_bad = int(df.bad_pointing.sum())
    note = f'n = {len(good)} scans' + (f'\n({n_bad} excluded: bad pointing)' if n_bad else '')
    ax.set_title(f'{title}\n{note}', fontsize=9, pad=12)
    ax.set_title(f'{panel_label})', loc='left', fontsize=10, pad=12)


def shared_scale(df, groups):
    """Radial limit and count ticks shared by all panels (groups are row masks of df)."""
    max_count = max(sector_counts(df[~df.bad_pointing & mask]).max() for mask in groups)
    rticks = [t for t in MaxNLocator(nbins=4, integer=True).tick_values(0, max_count) if 0 < t <= max_count]
    return 1.05 * max_count, rticks


@rule(
    inputs=scan_csvs(),
    outputs={'fig': str(OUTDIR / 'azimuth_roses_all.pdf')},
    depends_on=[extract_scan_azimuths],
    uses={'load_scans': load_scans, 'plot_rose': plot_rose, 'shared_scale': shared_scale,
          'RADARS': RADARS, 'RADAR_LABELS': RADAR_LABELS, 'CASES': CASES, 'IOP': IOP},
)
def plot_azimuth_roses_all(inputs, outputs):
    df = load_scans(inputs)
    rmax, rticks = shared_scale(df, [df.radar == radar for radar in RADARS])

    # Spacing set by hand: constrained layout ignores the polar N/S tick labels.
    fig, axes = plt.subplots(1, 2, figsize=(7, 3.9), subplot_kw={'projection': 'polar'})
    fig.subplots_adjust(left=0.04, right=0.96, bottom=0.06, top=0.86, wspace=0.2)
    for i, (ax, radar) in enumerate(zip(axes, RADARS)):
        plot_rose(ax, df[df.radar == radar], radar, rmax, rticks,
                  f'{RADAR_LABELS[radar]}, {" and ".join(IOP[c] for c in CASES)}',
                  string.ascii_lowercase[i])
    fig.savefig(outputs['fig'], bbox_inches='tight', pad_inches=0.02)
    plt.close(fig)


@rule(
    inputs=scan_csvs(),
    outputs={'fig': str(OUTDIR / 'azimuth_roses_by_case.pdf')},
    depends_on=[extract_scan_azimuths],
    uses={'load_scans': load_scans, 'plot_rose': plot_rose, 'shared_scale': shared_scale,
          'RADARS': RADARS, 'RADAR_LABELS': RADAR_LABELS, 'CASES': CASES, 'IOP': IOP},
)
def plot_azimuth_roses_by_case(inputs, outputs):
    df = load_scans(inputs)
    cases = CASES
    rmax, rticks = shared_scale(df, [(df.radar == radar) & (df.case == case)
                                     for radar in RADARS for case in cases])

    fig, axes = plt.subplots(len(RADARS), len(cases), figsize=(3.5 * len(cases), 7.2),
                             subplot_kw={'projection': 'polar'})
    fig.subplots_adjust(left=0.02, right=0.98, bottom=0.04, top=0.9, wspace=0.3, hspace=0.45)
    # Panels lettered left-to-right, then top-to-bottom: CAMRa cases on the top row, Kepler below.
    for i, (ax, (radar, case)) in enumerate(zip(axes.flat, [(r, c) for r in RADARS for c in cases])):
        plot_rose(ax, df[(df.radar == radar) & (df.case == case)], radar, rmax, rticks,
                  f'{RADAR_LABELS[radar]}, {IOP[case]} ({case})', string.ascii_lowercase[i])
    fig.savefig(outputs['fig'], bbox_inches='tight', pad_inches=0.02)
    plt.close(fig)


@rule(
    outputs={'fig': str(OUTDIR / 'radar_max_range_map.pdf')},
    uses={'CustomOSGB': CustomOSGB, 'MAX_RANGE': MAX_RANGE, 'MAP_HALFWIDTH': MAP_HALFWIDTH,
          'RADARS': RADARS, 'RADAR_LABELS': RADAR_LABELS, 'RADAR_COLORS': RADAR_COLORS, 'Circle': Circle},
)
def plot_radar_range_map(outputs):
    crs = CustomOSGB()
    x0, y0 = crs.transform_point(conf.CHILBOLTON_LON, conf.CHILBOLTON_LAT, ccrs.Geodetic())
    # No constrained layout: it drops cartopy's gridline labels; bbox_inches='tight' on save instead.
    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw={'projection': crs})
    ax.set_extent([x0 - MAP_HALFWIDTH, x0 + MAP_HALFWIDTH, y0 - MAP_HALFWIDTH, y0 + MAP_HALFWIDTH], crs=crs)
    ax.coastlines('10m', linewidth=0.6, color='0.45')
    gl = ax.gridlines(draw_labels=True, linewidth=0.4, color='0.85')
    gl.top_labels = gl.right_labels = False

    for radar in RADARS:
        r = MAX_RANGE[radar]
        label = f'{RADAR_LABELS[radar]}: {r / 1e3:.0f} km'
        ax.add_patch(Circle((x0, y0), r, fill=False, edgecolor=RADAR_COLORS[radar], linewidth=2,
                            label=label, zorder=3))
        ax.text(x0, y0 + r, label, fontsize=8, color='0.2', ha='center', va='bottom', zorder=4,
                bbox=dict(facecolor='white', edgecolor='none', alpha=0.8, pad=1))
    ax.plot(x0, y0, marker='o', color='k', markersize=6, linestyle='none', label='Chilbolton', zorder=5)
    ax.legend(loc='lower right', fontsize=8, framealpha=0.9)
    # No upstream rule, so the output dir may not exist yet.
    Path(outputs['fig']).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(outputs['fig'], bbox_inches='tight', pad_inches=0.02)
    plt.close(fig)


# Copied unchanged from wescon-tools ctrl/remakefiles/kasbex_dev.py.
def find_matches(good_cam_paths, camtime, camaz, good_kep_paths, keptime, kepaz, tthresh=60, azthresh=0.2):
    """Finds all matches where kep times which are within tthresh of cam times (s), and az < 0.2"""
    # No longer symmetric in time - i.e. keptime must be greater than camtime.
    matches = []
    for i in range(len(camtime)):
        t0 = camtime[i]
        az0 = camaz[i]
        # tmatch = np.abs(t0 - keptime) < pd.Timedelta(seconds=tthresh)
        tmatch = (np.abs(t0 - keptime) < pd.Timedelta(seconds=tthresh)) & (t0 < keptime)
        # Smallest angle between the azimuths, so that e.g. 359.9 and 0.1 deg are 0.2 deg apart.
        azmatch = np.abs((az0 - kepaz + 180) % 360 - 180) < azthresh
        match = tmatch & azmatch
        if match.sum() == 1:
            j = np.where(match)[0][0]
            matches.append((True, good_cam_paths[i], t0, az0, good_kep_paths[j], keptime[j], kepaz[j]))
        elif match.sum() > 1:
            # Multiple matches.
            for j in np.where(match)[0]:
                # Choose the first time greater than camtime for current cam RHI.
                if keptime[j] > t0:
                    matches.append((True, good_cam_paths[i], t0, az0, good_kep_paths[j], keptime[j], kepaz[j]))
                    break

    # Go through and find correct place to insert all of the cam/kep unmatched scans.
    # There *has* to be a nicer way of doing this.
    # cam first.
    for i in range(len(camtime)):
        cam_insert = 0
        for j in range(len(matches)):
            if camtime[i] > matches[j][2]:
                cam_insert += 1
            elif camtime[i] == matches[j][2] and camaz[i] == matches[j][3]:
                cam_insert = None
                break
            elif camtime[i] < matches[j][2]:
                break
        if cam_insert is not None:
            matches.insert(cam_insert, (False, good_cam_paths[i], camtime[i], camaz[i], None, None, None))

    # now kep.
    for i in range(len(keptime)):
        kep_insert = 0
        for j in range(len(matches)):
            if matches[j][5] is not None:
                time = matches[j][5]
            else:
                time = matches[j][2]

            if keptime[i] > time:
                kep_insert += 1
            elif keptime[i] == time and kepaz[i] == matches[j][6]:
                kep_insert = None
                break
            elif keptime[i] < time:
                break
        if kep_insert is not None:
            matches.insert(kep_insert, (False, None, None, None, good_kep_paths[i], keptime[i], kepaz[i]))
    matches = pd.DataFrame(matches,
                           columns=['match', 'cam_path', 'cam_time', 'cam_az', 'kep_path', 'kep_time', 'kep_az'])

    return matches


MATCHES_README = """\
KASBEX CAMRa/Kepler matched RHI scans ({filename})

One row per matched pair of near-simultaneous RHI scans from CAMRa (ncas-radar-camra-1, S band) and Kepler
(ncas-mobile-ka-band-radar-1, Ka band), both at the Chilbolton Atmospheric Observatory, for KASBEX (2025).

Matching: for each CAMRa scan, a Kepler scan is matched if it starts 0-60 s after the CAMRa scan starts and the two
mean azimuths differ by less than 0.2 deg. If several Kepler scans qualify, the first is used. No Kepler scan is
matched to more than one CAMRa scan. Scan time is the start time (time_coverage_start); scan azimuth is the circular
mean of the ray azimuths. Kepler scans with invalid pointing data (elevation < -90 deg; {n_bad} scans) are excluded.

Columns:
  case                 campaign day, YYYYMMDD
  cam_file, kep_file   L1 file names (CAMRa v1.0.1; Kepler v1.0.1, corrected by the KASBEX team)
  cam_time, kep_time   scan start time, UTC, ISO 8601
  cam_azimuth_deg,
  kep_azimuth_deg      mean scan azimuth, degrees clockwise from true north
  time_lag_s           kep_time - cam_time, seconds
  azimuth_diff_deg     kep_azimuth_deg - cam_azimuth_deg, wrapped to [-180, 180), degrees

Matched pairs per case:
{counts}
"""


@rule(
    inputs=scan_csvs(),
    outputs={
        'csv': str(OUTDIR / 'camra_kepler_matches' / 'camra_kepler_matches.csv'),
        'readme': str(OUTDIR / 'camra_kepler_matches' / 'camra_kepler_matches_README.txt'),
    },
    depends_on=[extract_scan_azimuths],
    uses={'find_matches': find_matches, 'load_scans': load_scans, 'RADARS': RADARS, 'MATCHES_README': MATCHES_README,
          'CASES': CASES},
)
def match_camra_kepler_scans(inputs, outputs):
    """Pair CAMRa and Kepler scans by start time and mean azimuth (see find_matches) and write one CSV for all cases."""
    df = load_scans(inputs)
    df['time_start'] = pd.to_datetime(df.time_start).dt.tz_localize(None)
    good = df[~df.bad_pointing]

    all_matches = []
    for case in CASES:
        scans = []
        for radar in RADARS:
            d = good[(good.case == case) & (good.radar == radar)]
            scans += [d.file.tolist(), d.time_start.values, d.azimuth.values]
        matched = find_matches(*scans)
        matches = matched[matched.match].copy()
        # Make sure that no Kepler scan is matched to more than one CAMRa scan.
        assert matches.kep_path.duplicated().sum() == 0
        matches.insert(0, 'case', case)
        all_matches.append(matches)
        print(f'{case}: {len(matches)} matches')
    m = pd.concat(all_matches, ignore_index=True)

    out = pd.DataFrame({
        'case': m.case,
        'cam_file': m.cam_path,
        'cam_time': pd.to_datetime(m.cam_time).dt.strftime('%Y-%m-%dT%H:%M:%SZ'),
        'cam_azimuth_deg': m.cam_az.astype(float).round(4),
        'kep_file': m.kep_path,
        'kep_time': pd.to_datetime(m.kep_time).dt.strftime('%Y-%m-%dT%H:%M:%SZ'),
        'kep_azimuth_deg': m.kep_az.astype(float).round(4),
        'time_lag_s': (pd.to_datetime(m.kep_time) - pd.to_datetime(m.cam_time)).dt.total_seconds().round(3),
        'azimuth_diff_deg': ((m.kep_az.astype(float) - m.cam_az.astype(float) + 180) % 360 - 180).round(4),
    })
    Path(outputs['csv']).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(outputs['csv'], index=False)

    counts = out.groupby('case').size().reindex(CASES, fill_value=0)
    Path(outputs['readme']).write_text(MATCHES_README.format(
        filename=Path(outputs['csv']).name,
        n_bad=int(df.bad_pointing.sum()),
        counts='\n'.join(f'  {case}  {n}' for case, n in counts.items()) + f'\n  total     {counts.sum()}',
    ))

# Greys for plots of pairs, one per IOP.
PAIR_GREYS = ['0.25', '0.65']
# Half-range (deg) of the azimuth-difference axis.
AZDIFF_YLIM = 0.025


def load_matches(path):
    m = pd.read_csv(path, dtype={'case': str})
    m['cam_time'] = pd.to_datetime(m.cam_time)
    m['kep_time'] = pd.to_datetime(m.kep_time)
    return m


@rule(
    inputs={'csv': match_camra_kepler_scans.outputs['csv']},
    outputs={'fig': str(OUTDIR / 'camra_kepler_time_lag_hist.pdf')},
    depends_on=[match_camra_kepler_scans],
    uses={'load_matches': load_matches, 'PAIR_GREYS': PAIR_GREYS, 'CASES': CASES, 'IOP': IOP},
)
def plot_time_lag_histogram(inputs, outputs):
    """Histogram of CAMRa-to-Kepler start-time delays (5 s bins over the 0-60 s window), stacked by IOP."""
    m = load_matches(inputs['csv'])
    lags = [m.time_lag_s[m.case == case] for case in CASES]
    labels = [f'{IOP[case]}: n = {len(lag)}, median = {lag.median():.0f} s' for case, lag in zip(CASES, lags)]
    fig, ax = plt.subplots(figsize=(4.5, 3.2), layout='constrained')
    ax.hist(lags, bins=np.arange(0, 61, 5), stacked=True, color=PAIR_GREYS[:len(CASES)], edgecolor='white',
            linewidth=1.2, label=labels, zorder=3)
    ax.set_xlim(0, 60)
    ax.set_xticks(np.arange(0, 61, 10))
    ax.set_xlabel('CAMRa to Kepler scan start delay (s)')
    ax.set_ylabel('Number of matched scan pairs')
    ax.grid(axis='y', color='0.9', linewidth=0.6)
    ax.set_axisbelow(True)
    ax.spines[['top', 'right']].set_visible(False)
    ax.legend(title=f'All: n = {len(m)}, median = {m.time_lag_s.median():.0f} s', fontsize=8, title_fontsize=8,
              frameon=False, loc='upper right')
    fig.savefig(outputs['fig'], bbox_inches='tight', pad_inches=0.02)
    plt.close(fig)


@rule(
    inputs={'csv': match_camra_kepler_scans.outputs['csv']},
    outputs={'fig': str(OUTDIR / 'camra_kepler_azimuth_difference.pdf')},
    depends_on=[match_camra_kepler_scans],
    uses={'load_matches': load_matches, 'PAIR_GREYS': PAIR_GREYS, 'CASES': CASES, 'IOP': IOP,
          'AZDIFF_YLIM': AZDIFF_YLIM},
)
def plot_azimuth_difference(inputs, outputs):
    """Kepler minus CAMRa mean scan azimuth of each matched pair, by IOP (jittered points and a box plot).

    The matching window is |delta azimuth| < 0.2 deg; the axis is zoomed to +-AZDIFF_YLIM deg, and pairs outside it
    are drawn as triangles at the edge.
    """
    m = load_matches(inputs['csv'])
    rng = np.random.default_rng(0)
    fig, ax = plt.subplots(figsize=(4.5, 3.2), layout='constrained')
    for i, case in enumerate(CASES):
        d = m.azimuth_diff_deg[m.case == case].values
        x = i + rng.uniform(-0.25, 0.25, len(d))
        inside = np.abs(d) <= AZDIFF_YLIM
        ax.scatter(x[inside], d[inside], s=5, color=PAIR_GREYS[i], alpha=0.5, linewidths=0, zorder=3)
        for sign, marker in [(-1, 'v'), (1, '^')]:
            out = sign * d > AZDIFF_YLIM
            if out.any():
                edge = sign * AZDIFF_YLIM * 0.97
                ax.scatter(x[out], np.full(out.sum(), edge), marker=marker, s=18, color=PAIR_GREYS[i], zorder=3)
                ax.annotate(', '.join(f'{v:+.2f}°' for v in d[out]), (x[out][0], edge), xytext=(6, 0),
                            textcoords='offset points', va='center', fontsize=7)
        ax.boxplot(d, positions=[i], widths=0.6, showfliers=False, zorder=4,
                   medianprops=dict(color='k', linewidth=1.5), boxprops=dict(linewidth=1),
                   whiskerprops=dict(linewidth=1), capprops=dict(linewidth=1))
        ax.text(i, AZDIFF_YLIM * 1.03, f'median {np.median(d):+.3f}°, n = {len(d)}', ha='center', va='bottom',
                fontsize=8)
    ax.axhline(0, color='0.8', linewidth=0.6, zorder=0)
    ax.set_xticks(range(len(CASES)), [f'{IOP[c]}\n({c})' for c in CASES])
    ax.set_xlim(-0.6, len(CASES) - 0.4)
    ax.set_ylim(-AZDIFF_YLIM, AZDIFF_YLIM)
    ax.set_ylabel('Kepler $-$ CAMRa scan azimuth (°)')
    ax.spines[['top', 'right']].set_visible(False)
    fig.savefig(outputs['fig'], bbox_inches='tight', pad_inches=0.02)
    plt.close(fig)


@rule(
    inputs={**scan_csvs(), 'matches': match_camra_kepler_scans.outputs['csv']},
    outputs={'fig': str(OUTDIR / 'scan_timeline.pdf')},
    depends_on=[extract_scan_azimuths, match_camra_kepler_scans],
    uses={'load_scans': load_scans, 'load_matches': load_matches, 'RADARS': RADARS, 'RADAR_LABELS': RADAR_LABELS,
          'RADAR_COLORS': RADAR_COLORS, 'CASES': CASES, 'IOP': IOP},
)
def plot_scan_timeline(inputs, outputs):
    """For each IOP (columns): mean azimuth of every RHI against time (top), and RHIs and matched pairs per 15 min
    (bottom). Panels are lettered left to right, then top to bottom."""
    m = load_matches(inputs['matches'])
    df = load_scans({k: v for k, v in inputs.items() if k != 'matches'})
    df['time_start'] = pd.to_datetime(df.time_start)
    df = df[~df.bad_pointing]

    fig, axes = plt.subplots(2, len(CASES), figsize=(7.5, 5.2), sharey='row', layout='constrained',
                             gridspec_kw={'height_ratios': [2, 1]})
    for col, case in enumerate(CASES):
        d = df[df.case == case]
        mm = m[m.case == case]
        day = pd.Timestamp(case, tz='UTC')
        hours = lambda t: (t - day).dt.total_seconds() / 3600
        ax = axes[0, col]
        for radar, marker, size in [('camra', 'o', 7), ('kepler', '.', 5)]:
            r = d[d.radar == radar]
            ax.scatter(hours(r.time_start), r.azimuth, s=size, marker=marker, color=RADAR_COLORS[radar],
                       linewidths=0, alpha=0.8, label=f'{RADAR_LABELS[radar]} ({len(r)} RHIs)', zorder=3)
        ax.set_ylim(0, 360)
        ax.set_yticks(range(0, 361, 90))
        ax.set_title(f'{IOP[case]} ({case}), {len(mm)} matched pairs', fontsize=9)
        ax.legend(fontsize=7, loc='upper left', markerscale=1.5, frameon=False)

        ax = axes[1, col]
        bins = np.arange(np.floor(hours(d.time_start).min()), np.ceil(hours(d.time_start).max()) + 0.25, 0.25)
        for radar in RADARS:
            n = np.histogram(hours(d.time_start[d.radar == radar]), bins)[0]
            ax.stairs(n, bins, color=RADAR_COLORS[radar], linewidth=1.2, label=f'{RADAR_LABELS[radar]} RHIs')
        n = np.histogram(hours(mm.cam_time), bins)[0]
        ax.stairs(n, bins, color='0.35', fill=True, alpha=0.5, label='Matched pairs')
        ax.set_xlabel('Time (UTC, h)')
        if col == 0:
            ax.legend(fontsize=7, loc='upper left', frameon=False)
    axes[0, 0].set_ylabel('Scan azimuth (°)')
    axes[1, 0].set_ylabel('Scans per 15 min')
    for row in axes:
        for ax in row:
            ax.grid(color='0.92', linewidth=0.6)
            ax.set_axisbelow(True)
    for i, ax in enumerate(axes.flat):
        ax.set_title(f'{string.ascii_lowercase[i]})', loc='left', fontsize=10)
    fig.savefig(outputs['fig'], bbox_inches='tight', pad_inches=0.02)
    plt.close(fig)


def convective_inputs(case):
    # The matched pairs, plus every RHI of the case (one key per file) since the pairs are only known at run time.
    inputs = {'matches': match_camra_kepler_scans.outputs['csv']}
    for radar in RADARS:
        inputs.update({f'{radar}_{i}': str(p) for i, p in enumerate(conf.l1_paths(case, radar))})
    return inputs


@rule(
    inputs=convective_inputs,
    outputs={'csv': str(OUTDIR / 'quicklooks' / 'convective_candidates_{case}.csv')},
    matrix={'case': CASES},
    depends_on=[match_camra_kepler_scans],
    uses={'load_matches': load_matches, 'RADARS': RADARS},
)
def rank_convective_pairs(inputs, outputs, case):
    """Echo tops (m above MSL) of each matched pair within 2-36 km ground range, sorted by the lower of the CAMRa
    10 dBZ and Kepler 0 dBZ tops. Used to choose config.QUICKLOOK_PAIRS['convective'] by eye."""
    paths = {Path(p).name: p for k, p in inputs.items() if k != 'matches'}
    m = load_matches(inputs['matches'])
    rows = []
    for _, pair in m[m.case == case].iterrows():
        cam = rhi.read_rhi(paths[pair.cam_file], 'camra', ('dbz',), max_range=40e3)
        kep = rhi.read_rhi(paths[pair.kep_file], 'kepler', ('dbz',), max_range=40e3)
        rows.append({'cam_file': pair.cam_file, 'kep_file': pair.kep_file, 'azimuth_deg': pair.cam_azimuth_deg,
                     'cam_top_10dbz_m': rhi.echo_top(cam, 10), 'cam_top_20dbz_m': rhi.echo_top(cam, 20),
                     'kep_top_0dbz_m': rhi.echo_top(kep, 0)})
    out = pd.DataFrame(rows)
    out['score_m'] = out[['cam_top_10dbz_m', 'kep_top_0dbz_m']].min(axis=1)
    Path(outputs['csv']).parent.mkdir(parents=True, exist_ok=True)
    out.sort_values('score_m', ascending=False).to_csv(outputs['csv'], index=False, float_format='%.1f')


QUICKLOOK_QUANTITIES = ['dbz', 'snr', 'vel', 'width']
# Ground range and height limits of the quicklooks (km): Kepler's maximum range, and above the deepest echoes.
QUICKLOOK_XLIM = (0, 38.4)
QUICKLOOK_YLIM = (0, 10)


def pair_files(matches_csv, name):
    """CAMRa and Kepler L1 paths of a pair in config.QUICKLOOK_PAIRS."""
    case, cam_time = conf.QUICKLOOK_PAIRS[name]
    m = load_matches(matches_csv)
    row = m[(m.case == case) & m.cam_file.str.contains(f'_{cam_time}_')]
    assert len(row) == 1, f'{name}: no matched pair for CAMRa {cam_time}'
    row = row.iloc[0]
    cam = [p for p in conf.l1_paths(case, 'camra') if p.name == row.cam_file][0]
    kep = [p for p in conf.l1_paths(case, 'kepler') if p.name == row.kep_file][0]
    return case, cam, kep


def pair_title(r, case):
    return (f'{RADAR_LABELS[r.radar]}, {IOP[case]}, {r.time_start[11:19]} UTC, az {r.azimuth:.2f}°')


def draw_pair(fig, axes, rhis, case, quantities):
    """Rows: quantities; columns: CAMRa, Kepler. Panels lettered left to right, then top to bottom."""
    letters = iter(string.ascii_lowercase)
    for i, q in enumerate(quantities):
        for j, radar in enumerate(RADARS):
            ax = axes[i, j]
            mesh = rhi.plot_rhi(ax, rhis[radar], q, QUICKLOOK_XLIM, QUICKLOOK_YLIM)
            fig.colorbar(mesh, ax=ax, label=rhi.LABELS[q], pad=0.02, aspect=15)
            if i == 0:
                ax.set_title(pair_title(rhis[radar], case), fontsize=9)
            ax.set_title(f'{next(letters)})', loc='left', fontsize=10)
            if i == len(quantities) - 1:
                ax.set_xlabel('Ground range (km)')
            if j == 0:
                ax.set_ylabel('Height (km)')


@rule(
    inputs={'matches': match_camra_kepler_scans.outputs['csv']},
    outputs={'fig': str(OUTDIR / 'quicklooks' / 'quicklook_{name}_pair.pdf')},
    matrix={'name': list(conf.QUICKLOOK_PAIRS)},
    depends_on=[match_camra_kepler_scans],
    uses={'pair_files': pair_files, 'draw_pair': draw_pair, 'pair_title': pair_title, 'load_matches': load_matches,
          'QUICKLOOK_QUANTITIES': QUICKLOOK_QUANTITIES, 'QUICKLOOK_XLIM': QUICKLOOK_XLIM,
          'QUICKLOOK_YLIM': QUICKLOOK_YLIM, 'RADARS': RADARS, 'RADAR_LABELS': RADAR_LABELS, 'IOP': IOP},
)
def plot_quicklook(inputs, outputs, name):
    """Reflectivity, SNR, radial velocity (as in the L1: not dealiased, colour scale +-Nyquist) and spectrum width of
    a matched pair. CAMRa gates are masked by their QC flags; Kepler's are masked in the L1 (SNR < about -15 dB)."""
    case, cam, kep = pair_files(inputs['matches'], name)
    rhis = {'camra': rhi.read_rhi(cam, 'camra', max_range=40e3), 'kepler': rhi.read_rhi(kep, 'kepler', max_range=40e3)}
    fig, axes = plt.subplots(len(QUICKLOOK_QUANTITIES), 2, figsize=(9, 10), sharex=True, sharey=True,
                             layout='constrained')
    draw_pair(fig, axes, rhis, case, QUICKLOOK_QUANTITIES)
    fig.savefig(outputs['fig'], bbox_inches='tight', pad_inches=0.02, dpi=200)
    plt.close(fig)


@rule(
    inputs={'matches': match_camra_kepler_scans.outputs['csv']},
    outputs={'fig': str(OUTDIR / 'reflectivity_comparison_convective_pair.pdf')},
    depends_on=[match_camra_kepler_scans],
    uses={'pair_files': pair_files, 'draw_pair': draw_pair, 'pair_title': pair_title, 'load_matches': load_matches,
          'QUICKLOOK_XLIM': QUICKLOOK_XLIM, 'QUICKLOOK_YLIM': QUICKLOOK_YLIM, 'RADARS': RADARS,
          'RADAR_LABELS': RADAR_LABELS, 'IOP': IOP},
)
def plot_reflectivity_comparison(inputs, outputs):
    """CAMRa and Kepler reflectivity side by side for the convective pair (config.QUICKLOOK_PAIRS['convective'])."""
    case, cam, kep = pair_files(inputs['matches'], 'convective')
    rhis = {'camra': rhi.read_rhi(cam, 'camra', ('dbz',), max_range=40e3),
            'kepler': rhi.read_rhi(kep, 'kepler', ('dbz',), max_range=40e3)}
    fig, axes = plt.subplots(1, 2, figsize=(9, 3), sharex=True, sharey=True, layout='constrained', squeeze=False)
    draw_pair(fig, axes, rhis, case, ['dbz'])
    fig.savefig(outputs['fig'], bbox_inches='tight', pad_inches=0.02, dpi=200)
    plt.close(fig)


rmk.rules_from_current_module()
