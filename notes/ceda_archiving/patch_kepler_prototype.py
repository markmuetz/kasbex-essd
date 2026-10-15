"""PROTOTYPE: patch KASBEX Kepler L1 v1.0.0 metadata to pass NCAS-Radar checksit. Data values are copied unchanged.

Usage: python patch_kepler_prototype.py <src.nc> <dst.nc>

Tested on one file (ncas-mobile-ka-band-radar-1_cao_20250902-111721_rhi_l1_v1.0.0.nc), 2026-10-15: the output passes
checksit and all variable values are identical to the input. Reprocessing with kepler-radar-utils >= v1.1.0 is the
preferred fix (see README.md). Before using this for real it would also need to:
- bump the product version (file name and product_version attribute), agreeing the number with the data creator;
- append a dated processing step to `history` (who, where, what script/version, what changed), replacing the
  placeholder line below;
- skip or separately handle the 60 bad-pointing scans on 20250909, which metadata changes cannot fix.
Values below come from the CCREST-M Kepler v1.0.1 files (instrument details) and the KASBEX CAMRa files (project).
"""
import sys
import netCDF4

src, dst = sys.argv[1], sys.argv[2]
DOUBLE = {'latitude', 'longitude', 'altitude'}
GLOBAL = {
    'comment': ' ',
    'source': 'NCAS Ka-Band Mobile Cloud Radar unit 1',
    'instrument_manufacturer': 'Meteorologische Messtechnik (Metek) GmbH',
    'instrument_model': 'MIRA-35S',
    'instrument_serial_number': 'BX3C',
    'instrument_pid': 'https://hdl.handle.net/21.12132/3.b7a8298b7a54405f',
    'project': 'Ka- and S-band Experiment (KASBEX)',
    'project_principal_investigator_url': 'https://orcid.org/0000-0002-6851-7351',
    'acknowledgement': ('This dataset was developed during Ka- and S-band Experiment (KASBEX). \nIt uses instrumentation '
                        'provided by the Atmospheric Measurement and Observation Facility (AMOF), part of NERC National '
                        'Capability.\nUsers should acknowledge the National Centre for Atmospheric Science (NCAS) as the '
                        'data provider.'),
    'platform': 'cao',
    'platform_altitude': '83.0 m',
}
VAR_ATTRS = {
    'time': {'long_name': 'time_since_time_reference'},
    'azimuth': {'long_name': 'azimuth_angle_from_true_north', 'proposed_standard_name': 'ray_azimuth_angle'},
    'elevation': {'long_name': 'elevation_angle_from_horizontal_plane', 'proposed_standard_name': 'ray_elevation_angle'},
    'radar_measured_transmit_power_h': {'units': 'dBm'},
}
DROP_VAR_ATTRS = {'azimuth': ['standard_name'], 'elevation': ['standard_name']}

with netCDF4.Dataset(src) as s, netCDF4.Dataset(dst, 'w', format=s.data_model) as d:
    for name, dim in s.dimensions.items():
        d.createDimension(name, None if dim.isunlimited() else len(dim))
    for name, v in s.variables.items():
        dtype = 'f8' if name in DOUBLE else v.datatype
        fill = v.getncattr('_FillValue') if '_FillValue' in v.ncattrs() else None
        filt = v.filters() or {}
        nv = d.createVariable(name, dtype, v.dimensions, fill_value=fill,
                              zlib=bool(filt.get('zlib')), complevel=filt.get('complevel', 4), shuffle=bool(filt.get('shuffle')))
        attrs = {k: v.getncattr(k) for k in v.ncattrs() if k != '_FillValue'}
        for k in DROP_VAR_ATTRS.get(name, []):
            attrs.pop(k, None)
        attrs.update(VAR_ATTRS.get(name, {}))
        nv.setncatts(attrs)
        v.set_auto_maskandscale(False); nv.set_auto_maskandscale(False)
        nv[...] = v[...]
    g = {k: s.getncattr(k) for k in s.ncattrs()}
    g.update(GLOBAL)
    g['history'] = g.get('history', '') + '\nPROTOTYPE metadata patch for NCAS-Radar compliance (no data values changed)'
    d.setncatts(g)
