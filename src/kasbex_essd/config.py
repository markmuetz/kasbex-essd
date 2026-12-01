"""Paths and constants for the KASBEX ESSD processing."""
from pathlib import Path

OUTPUT_VN = 'v0.2'  # v0.2: Kepler L1 v1.0.1, IOP03 and IOP05 only

# Original CAMRa/Kepler L1 files (Chris Walden): <L1_DIR>/<radar>/L1/<case>/. L1_GLOB matches the RHIs.
L1_DIR = Path('/gws/ssde/j25a/ncas_radar/vol2/cjw/projects/kasbex')
L1_GLOB = {
    'camra': 'ncas-radar-camra-1_cao_2025????-??????_rhi_l1_v1.0.1.nc',
    'kepler': 'ncas-mobile-ka-band-radar-1_cao_2025????-??????_rhi_l1_v1.0.0.nc',
}
OUTDIR = Path('/gws/ssde/j25b/parachute/mmuetz/data/kasbex/essd') / OUTPUT_VN

# Corrected Kepler L1 (kasbex_essd.kepler_fix), staged for the CEDA deposit: <KEPLER_FIX_DIR>/<case>/*.nc.
KEPLER_FIX_DIR = Path('/gws/ssde/j25b/parachute/mmuetz/data/kasbex/ceda_staging/ncas-mobile-ka-band-radar-1/v1.0.1')

# Campaign days with coordinated CAMRa/Kepler RHI scanning (IOP01-05).
CASES = ['20250819', '20250827', '20250902', '20250909', '20250911']
IOP = {case: f'IOP{i + 1:02d}' for i, case in enumerate(CASES)}
# The IOPs the ESSD paper describes (decided 2026-11): IOP03 and IOP05. The analysis pipeline uses only these.
PAPER_CASES = ['20250902', '20250911']

# Matched pairs for the quicklook figures, by CAMRa scan start (case, YYYYMMDD-hhmmss). 'example' is the pair in the
# paper draft; 'convective' is an isolated convective cell 10-16 km away with echo to ~7 km, chosen by eye from the
# top of convective_candidates_<case>.csv (it is entirely within Kepler's range, unlike the deeper cells at 30-38 km).
QUICKLOOK_PAIRS = {
    'example': ('20250911', '20250911-131817'),
    'convective': ('20250911', '20250911-153711'),
}

RADARS = ['camra', 'kepler']
RADAR_LABELS = {'camra': 'CAMRa', 'kepler': 'Kepler'}

# CAMRa location (WGS84) from the L1 file metadata; Kepler is ~70 m away at the same site.
CHILBOLTON_LAT = 51.14499
CHILBOLTON_LON = -1.43841


def l1_all_paths(case, radar):
    """Sorted original L1 files (any scan type: RHI, PPI, ...) for one case and radar ('camra' or 'kepler')."""
    instrument = L1_GLOB[radar].split('_')[0]
    return sorted((L1_DIR / radar / 'L1' / case).glob(f'{instrument}_cao_*_l1_v*.nc'))


def archive_paths(case, radar):
    """Sorted L1 files to be archived at CEDA (any scan type): CAMRa v1.0.1 as made by Chris, Kepler v1.0.1 as
    corrected by kasbex_essd.kepler_fix (without the bad-pointing scans)."""
    if radar == 'kepler':
        return sorted((KEPLER_FIX_DIR / case).glob('ncas-mobile-ka-band-radar-1_cao_*_l1_v1.0.1.nc'))
    return l1_all_paths(case, radar)


def l1_paths(case, radar):
    """Sorted RHI files of the archived L1 (see archive_paths) for one case and radar; used by the analysis."""
    return [p for p in archive_paths(case, radar) if '_rhi_' in p.name]
