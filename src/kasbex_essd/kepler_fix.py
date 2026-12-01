"""Make KASBEX Kepler L1 v1.0.0 files ready for CEDA: fix the north angle, the frequency and the metadata.

Chris Walden, who produced the L1 files, is unavailable, so this does the corrections that reprocessing with
kepler-radar-utils >= v1.1.0 would otherwise do. The evidence for each change is in
notes/essd_paper_data_facts.md (sections 2 and 5b) and notes/ceda_archiving/README.md.

Changes:
1. North angle. kepler-radar-utils sets azimuth = raw antenna azimuth + revised_northangle. IOP01-03 were
   processed with 55.5 deg, but the radar's own north angle was 55.62 deg (raw mmclx `northangle`, 1 Sep 2025
   onwards), which IOP04-05 used. Azimuths are 0.12 deg too low, as seen against CAMRa. Add
   NORTH_ANGLE - revised_northangle (from `history`) to `azimuth`, and to `fixed_angle` for RHIs.
   `azimuth_correction` is set to the north angle now applied (it said 55.9 in every file).
2. Frequency. `frequency` = 35.5 GHz is a default. The radar's wavelength (raw mmclx `lambda`) is 8.52916 mm,
   i.e. 35.149 GHz, which the stored Nyquist velocities already assume.
3. Metadata, for NCAS-Radar compliance (the 20 checksit errors). Values follow Chris's published CCREST-M Kepler
   v1.0.1 files (instrument) and the KASBEX CAMRa L1 files (project).
4. Product version v1.0.0 -> PRODUCT_VERSION, in the file name and attributes, plus a `history` line.

Data values other than azimuth, fixed_angle and frequency are copied unchanged.
Scans with broken pointing (60 on 20250909, elevation about -960 deg) cannot be recovered; is_bad_pointing finds them,
and the caller leaves them out.
"""
import datetime as dt
import getpass
import re
import socket
from pathlib import Path

import netCDF4
import numpy as np

PRODUCT_VERSION = 'v1.0.1'
NORTH_ANGLE = 55.62  # deg, raw mmclx `northangle` from 1 Sep 2025 onwards
WAVELENGTH = 0.008529161103069782  # m, raw mmclx `lambda` (constant Dec 2024 - Nov 2025)
SPEED_OF_LIGHT = 299792458.0
FREQUENCY = SPEED_OF_LIGHT / WAVELENGTH  # 35.149 GHz

GLOBAL_ATTRS = {
    # From CCREST-M Kepler v1.0.1 (kepler-radar-utils v1.1.0).
    'source': 'NCAS Ka-Band Mobile Cloud Radar unit 1',
    'instrument_manufacturer': 'Meteorologische Messtechnik (Metek) GmbH',
    'instrument_model': 'MIRA-35S',
    'instrument_serial_number': 'BX3C',
    'instrument_pid': 'https://hdl.handle.net/21.12132/3.b7a8298b7a54405f',
    'platform': 'cao',
    'platform_altitude': '83.0 m',
    # From the KASBEX CAMRa L1 v1.0.1 files.
    'project': 'Ka- and S-band Experiment (KASBEX)',
    'project_principal_investigator_url': 'https://orcid.org/0000-0002-6851-7351',
    'acknowledgement': ('This dataset was developed during Ka- and S-band Experiment (KASBEX). \nIt uses '
                        'instrumentation provided by the Atmospheric Measurement and Observation Facility (AMOF), part '
                        'of NERC National Capability.\nUsers should acknowledge the National Centre for Atmospheric '
                        'Science (NCAS) as the data provider.'),
    'product_version': PRODUCT_VERSION,
}
VAR_ATTRS = {
    'time': {'long_name': 'time_since_time_reference'},
    'azimuth': {'long_name': 'azimuth_angle_from_true_north', 'proposed_standard_name': 'ray_azimuth_angle'},
    'elevation': {'long_name': 'elevation_angle_from_horizontal_plane',
                  'proposed_standard_name': 'ray_elevation_angle'},
    'radar_measured_transmit_power_h': {'units': 'dBm'},
}
DROP_VAR_ATTRS = {'azimuth': ['standard_name'], 'elevation': ['standard_name']}
DOUBLE_VARS = {'latitude', 'longitude', 'altitude'}


def output_name(path):
    """ncas-..._rhi_l1_v1.0.0.nc -> ncas-..._rhi_l1_<PRODUCT_VERSION>.nc"""
    name = Path(path).name
    new = re.sub(r'_l1_v[\d.]+\.nc$', f'_l1_{PRODUCT_VERSION}.nc', name)
    if new == name:
        raise ValueError(f'unexpected file name: {name}')
    return new


def applied_north_angle(history):
    """The revised_northangle that kepler-radar-utils applied, from the history attribute."""
    values = set(re.findall(r'revised_northangle=([\d.]+)deg', history))
    if len(values) != 1:
        raise ValueError(f'expected one revised_northangle in history, found {sorted(values)}: {history!r}')
    return float(values.pop())


def is_bad_pointing(path):
    """True for scans with broken pointing data (elevation < -90 deg)."""
    with netCDF4.Dataset(path) as ds:
        return bool(np.nanmin(np.ma.filled(ds['elevation'][:].astype(float), np.nan)) < -90)


def _shift_azimuth(values, fill, delta):
    out = values.astype('f8')
    ok = np.isfinite(out) if fill is None else (np.isfinite(out) & (values != fill))
    out[ok] = (out[ok] + delta) % 360
    return out.astype(values.dtype)


def fix_file(src, dst, repo_version='unknown'):
    """Write a corrected copy of the Kepler L1 file src to dst. Returns a dict describing what changed."""
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    with netCDF4.Dataset(src) as s:
        g = {k: s.getncattr(k) for k in s.ncattrs()}
        old_angle = applied_north_angle(g['history'])
        old_version = g.get('product_version', '?')
        delta = round(NORTH_ANGLE - old_angle, 6)
        sweep_mode = s['sweep_mode'][0].tobytes().decode().strip('\x00 ').lower()

        with netCDF4.Dataset(dst, 'w', format=s.data_model) as d:
            for name, dim in s.dimensions.items():
                d.createDimension(name, None if dim.isunlimited() else len(dim))
            for name, v in s.variables.items():
                dtype = 'f8' if name in DOUBLE_VARS else v.datatype
                fill = v.getncattr('_FillValue') if '_FillValue' in v.ncattrs() else None
                filt = v.filters() or {}
                nv = d.createVariable(name, dtype, v.dimensions, fill_value=fill, zlib=bool(filt.get('zlib')),
                                      complevel=filt.get('complevel', 4), shuffle=bool(filt.get('shuffle')),
                                      chunksizes=None if v.chunking() == 'contiguous' else v.chunking())
                attrs = {k: v.getncattr(k) for k in v.ncattrs() if k != '_FillValue'}
                for k in DROP_VAR_ATTRS.get(name, []):
                    attrs.pop(k, None)
                attrs.update(VAR_ATTRS.get(name, {}))
                nv.setncatts(attrs)

                v.set_auto_maskandscale(False)
                nv.set_auto_maskandscale(False)
                data = v[...]
                if name in DOUBLE_VARS:
                    # The float32 values were 5-decimal numbers (51.14471, -1.43935, 87.0): store them as such.
                    data = np.round(np.asarray(data, 'f8'), 5)
                elif name == 'azimuth' and delta:
                    data = _shift_azimuth(np.asarray(data), fill, delta)
                elif name == 'fixed_angle' and delta and sweep_mode == 'rhi':
                    data = _shift_azimuth(np.asarray(data), fill, delta)
                elif name == 'frequency':
                    data = np.full(np.shape(data), FREQUENCY, dtype=v.datatype)
                elif name == 'azimuth_correction':
                    data = np.full(np.shape(data), NORTH_ANGLE, dtype=v.datatype)
                nv[...] = data

            changes = []
            if delta:
                changes.append(f'azimuth{" and fixed_angle" if sweep_mode == "rhi" else ""} +{delta:g} deg '
                               f'(north angle {old_angle:g} -> {NORTH_ANGLE:g} deg, the radar\'s own setting)')
            changes.append(f'azimuth_correction set to {NORTH_ANGLE:g} deg')
            changes.append(f'frequency set to {FREQUENCY / 1e9:.3f} GHz from the radar wavelength '
                           f'{WAVELENGTH * 1e3:.5f} mm (was a 35.5 GHz default)')
            changes.append('metadata made compliant with NCAS-Radar-1.0')

            g.update(GLOBAL_ATTRS)
            g['comment'] = ('Corrected from product v1.0.0 by the KASBEX team: ' + '; '.join(changes) + '.')
            g['last_revised_date'] = now.strftime('%Y-%m-%dT%H:%M:%SZ')
            g['history'] = (g['history'].rstrip() + '\n' + now.strftime('%a %b %d %H:%M:%S %Y')
                            + f' - user:{getpass.getuser()} machine:{socket.gethostname()} '
                            f'kasbex-essd {repo_version} kasbex_essd.kepler_fix: product {old_version}'
                            f' -> {PRODUCT_VERSION}: ' + '; '.join(changes))
            g['product_version'] = PRODUCT_VERSION
            d.setncatts(g)
    return {'src': str(src), 'dst': str(dst), 'sweep_mode': sweep_mode, 'old_north_angle': old_angle,
            'azimuth_shift_deg': delta}
