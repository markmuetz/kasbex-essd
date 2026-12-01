"""Read CAMRa/Kepler RHI files onto a ground-range/height grid and draw quicklooks. No regridding: each field is
drawn on its own rays and gates.

Beam heights use the 4/3 effective-earth-radius model. CAMRa moments are not masked in the files, so each CAMRa field
is masked where its own QC flag or the reflectivity QC flag (QC_DBZ_H: low SNR H or V, low correlation, high spectrum
width) is not 0 (good): the velocity and width flags alone let clear-air noise through. Kepler moments are already
masked in the files (SNR below about -15 dB).
"""
from dataclasses import dataclass, field

import netCDF4
import numpy as np

EARTH_RADIUS = 6371e3
KE = 4 / 3

# Field name and QC-flag variable (CAMRa only) for each quantity.
FIELDS = {
    'camra': {'dbz': ('DBZ_H', 'QC_DBZ_H'), 'snr': ('SNR_H', 'QC_DBZ_H'), 'vel': ('VEL_HV', 'QC_VEL_HV'),
              'width': ('SPW_HV', 'QC_SPW_HV')},
    'kepler': {'dbz': ('DBZ', None), 'snr': ('SNR', None), 'vel': ('VEL', None), 'width': ('WIDTH', None)},
}
LABELS = {'dbz': 'Reflectivity (dBZ)', 'snr': 'SNR (dB)', 'vel': 'Radial velocity (m s$^{-1}$)',
          'width': 'Spectrum width (m s$^{-1}$)'}
STYLE = {'dbz': dict(cmap='viridis', vmin=-30, vmax=50), 'snr': dict(cmap='magma', vmin=-20, vmax=40),
         'vel': dict(cmap='RdBu_r'), 'width': dict(cmap='cividis', vmin=0, vmax=3)}


def beam_geometry(rng, elevation_deg, antenna_altitude):
    """Ground range and height above mean sea level (m) of each gate, 4/3 earth radius. rng: (gate,), elev: (ray,)."""
    r = rng[None, :]
    el = np.radians(elevation_deg)[:, None]
    a = KE * EARTH_RADIUS
    h = np.sqrt(r ** 2 + a ** 2 + 2 * r * a * np.sin(el)) - a
    s = a * np.arcsin(r * np.cos(el) / (a + h))
    return s, h + antenna_altitude


@dataclass
class RHI:
    radar: str
    path: str
    time_start: str
    azimuth: float
    nyquist: float
    ground_range: np.ndarray  # m, (ray, gate)
    height: np.ndarray  # m above mean sea level, (ray, gate)
    fields: dict = field(default_factory=dict)  # quantity -> masked array (ray, gate)


def read_rhi(path, radar, quantities=('dbz', 'snr', 'vel', 'width'), max_range=None):
    """Read an RHI file. Gates at or before the antenna (range <= 0) and beyond max_range (m) are dropped."""
    with netCDF4.Dataset(path) as ds:
        rng = np.asarray(ds['range'][:], float)
        keep = rng > 0
        if max_range is not None:
            keep &= rng <= max_range
        gates = np.where(keep)[0]
        g0, g1 = gates[0], gates[-1] + 1
        elev = np.asarray(ds['elevation'][:], float)
        order = np.argsort(elev, kind='stable')  # rays in elevation order, so the mesh is monotonic
        s, h = beam_geometry(rng[g0:g1], elev[order], float(ds['altitude'][...]))
        az = np.radians(np.asarray(ds['azimuth'][:], float))
        out = RHI(radar=radar, path=str(path), time_start=ds.getncattr('time_coverage_start'),
                  azimuth=float(np.degrees(np.arctan2(np.sin(az).mean(), np.cos(az).mean())) % 360),
                  nyquist=float(ds[FIELDS[radar]['vel'][0]].getncattr('field_limit_upper')),
                  ground_range=s, height=h)
        for q in quantities:
            name, qc = FIELDS[radar][q]
            data = np.ma.masked_invalid(ds[name][:, g0:g1].astype(float))[order]
            if qc is not None:
                bad = (np.asarray(ds[qc][:, g0:g1])[order] != 0) | (np.asarray(ds['QC_DBZ_H'][:, g0:g1])[order] != 0)
                data = np.ma.masked_where(bad, data)
            out.fields[q] = data
    return out


def echo_top(rhi, threshold_dbz, min_range=2e3, max_range=36e3):
    """Highest gate (m above MSL) with reflectivity >= threshold within [min_range, max_range] ground range."""
    z = rhi.fields['dbz']
    sel = (~np.ma.getmaskarray(z)) & (z.filled(-np.inf) >= threshold_dbz)
    sel &= (rhi.ground_range >= min_range) & (rhi.ground_range <= max_range)
    return float(rhi.height[sel].max()) if sel.any() else np.nan


def plot_rhi(ax, rhi, quantity, xlim_km, ylim_km, **kwargs):
    """Draw one field of an RHI on ground range/height axes (km); returns the QuadMesh for a colorbar."""
    style = dict(STYLE[quantity])
    if quantity == 'vel':
        style.update(vmin=-rhi.nyquist, vmax=rhi.nyquist)
    style.update(kwargs)
    mesh = ax.pcolormesh(rhi.ground_range / 1e3, rhi.height / 1e3, rhi.fields[quantity], shading='nearest',
                         rasterized=True, **style)
    ax.set_xlim(*xlim_km)
    ax.set_ylim(*ylim_km)
    ax.set_facecolor('0.93')
    return mesh
