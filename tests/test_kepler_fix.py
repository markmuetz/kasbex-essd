import numpy as np
import pytest

from kasbex_essd import kepler_fix as kf


def test_output_name():
    assert (kf.output_name('/x/ncas-mobile-ka-band-radar-1_cao_20250902-111721_rhi_l1_v1.0.0.nc')
            == f'ncas-mobile-ka-band-radar-1_cao_20250902-111721_rhi_l1_{kf.PRODUCT_VERSION}.nc')
    with pytest.raises(ValueError):
        kf.output_name('not_a_kepler_file.nc')


def test_applied_north_angle():
    hist = ('Wed Sep 03 08:19:50 2025 - user:cjwalden machine:sci-vm-03.jasmin.ac.uk KASBEX: Single-sweep RHI '
            'conversion, azimuth=99.9deg, revised_northangle=55.5deg')
    assert kf.applied_north_angle(hist) == 55.5
    with pytest.raises(ValueError):
        kf.applied_north_angle('no north angle here')
    with pytest.raises(ValueError):
        kf.applied_north_angle('revised_northangle=55.5deg\nrevised_northangle=55.62deg')


def test_shift_azimuth_wraps_and_keeps_fill():
    az = np.array([10.0, 359.95, -9999.0], dtype='f4')
    out = kf._shift_azimuth(az, np.float32(-9999.0), 0.12)
    assert out.dtype == np.float32
    np.testing.assert_allclose(out[:2], [10.12, 0.07], atol=1e-4)
    assert out[2] == -9999.0


def test_frequency_from_wavelength():
    assert kf.FREQUENCY == pytest.approx(35.149e9, rel=1e-4)
