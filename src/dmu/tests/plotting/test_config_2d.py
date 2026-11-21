'''
Module with tests for the 2D plotting config
'''
import pytest

from typing      import Final
from dmu         import LogStore
from dmu.plotting import Config2D

log=LogStore.add_logger('dmu:plotting:test_config_2d')

_CONFIG_LOCATIONS : Final[list[str]] = [
    '2d/mass_q2_rk.yaml',
    '2d/mass_q2_rkst.yaml',
    '2d/mass_high_q2.yaml',
    '2d/ep_em_pide_rk.yaml',
    '2d/ep_em_pide_rkst.yaml',
    '2d/ep_em_momentum.yaml',
    '2d/cmb_prc_rk.yaml',
    '2d/cmb_prc_rkst.yaml']
'''Paths, WRT the `rx_plotter_data` package, of all the 2D plot config files'''
# ----------------------
@pytest.mark.parametrize('loc', _CONFIG_LOCATIONS)
def test_load_all(loc : str):
    '''
    Loads a 2D config file and validates it against the model

    Parameters
    ------------
    loc: Path of config file, WRT the `rx_plotter_data` package
    '''
    log.info(f'Loading: {loc}')
    cfg = Config2D.from_package(
        package = 'rx_plotter_data',
        loc     = loc)

    assert len(cfg.plots_2d) > 0
    assert len(cfg.axes) > 0
