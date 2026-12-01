"""Paths and constants for the KASBEX ESSD processing."""
from pathlib import Path

OUTPUT_VN = 'v0.1'

# CAMRa/Kepler RHI L1 input files: <L1_DIR>/<radar>/L1/<case>/<L1_GLOB[radar]>.
L1_DIR = Path('/gws/ssde/j25a/ncas_radar/vol2/cjw/projects/kasbex')
L1_GLOB = {
    'camra': 'ncas-radar-camra-1_cao_2025????-??????_rhi_l1_v1.0.1.nc',
    'kepler': 'ncas-mobile-ka-band-radar-1_cao_2025????-??????_rhi_l1_v1.0.0.nc',
}
OUTDIR = Path('/gws/ssde/j25b/parachute/mmuetz/data/kasbex/essd') / OUTPUT_VN

# Corrected Kepler L1 (kasbex_essd.kepler_fix), staged for the CEDA deposit: <KEPLER_FIX_DIR>/<case>/*.nc.
KEPLER_FIX_DIR = Path('/gws/ssde/j25b/parachute/mmuetz/data/kasbex/ceda_staging/ncas-mobile-ka-band-radar-1/v1.0.1')

# Campaign days with coordinated CAMRa/Kepler RHI scanning.
CASES = ['20250819', '20250827', '20250902', '20250909', '20250911']

RADARS = ['camra', 'kepler']
RADAR_LABELS = {'camra': 'CAMRa', 'kepler': 'Kepler'}

# CAMRa location (WGS84) from the L1 file metadata; Kepler is ~70 m away at the same site.
CHILBOLTON_LAT = 51.14499
CHILBOLTON_LON = -1.43841


def l1_paths(case, radar):
    """Sorted RHI L1 files for one case and radar ('camra' or 'kepler')."""
    return sorted((L1_DIR / radar / 'L1' / case).glob(L1_GLOB[radar]))


def l1_all_paths(case, radar):
    """Sorted L1 netCDF files of any scan type (RHI, PPI, ...) for one case and radar."""
    instrument = L1_GLOB[radar].split('_')[0]
    return sorted((L1_DIR / radar / 'L1' / case).glob(f'{instrument}_cao_*_l1_v*.nc'))
