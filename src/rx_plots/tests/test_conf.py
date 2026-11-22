'''
Module with tests for the cutflow plotting configuration
'''
import pytest

from typing        import Final
from dmu           import LogStore
from dmu.generic   import available_configs
from rx_plotter_scripts import CutflowConf, Plot2DScriptConf

log=LogStore.add_logger('rx_plots:test:conf')

_DATA_PKG : Final[str] = 'rx_plotter_data'
'''Name of the data package holding the plot configs'''

_CFG_DIR : Final[str] = 'cutflow'
'''Subdirectory of the data package holding the cutflow configs'''

_2D_CFG_DIR : Final[str] = '2d'
'''Subdirectory of the data package holding the 2D plot configs'''

_CONFIG_LOCS : Final[list[str]] = [
    f'{_CFG_DIR}/{name}.yaml'
    for name in available_configs(package = _DATA_PKG, fpath = _CFG_DIR)]
'''Paths, WRT the rx_plotter_data package, of all the cutflow config files'''
# ----------------------
@pytest.mark.parametrize('loc', _CONFIG_LOCS)
def test_load_all(loc : str):
    '''
    Loads a cutflow config file and validates it against the model

    Parameters
    ------------
    loc: Path of config file, WRT the rx_plotter_data package
    '''
    log.info(f'Loading: {loc}')
    cfg = CutflowConf.from_package(
        package = _DATA_PKG,
        loc     = loc)

    assert len(cfg.plt.plots) > 0
# ----------------------
@pytest.mark.parametrize(
    'loc', [
        f'{_2D_CFG_DIR}/{name}.yaml'
        for name in available_configs(package = _DATA_PKG, fpath = _2D_CFG_DIR)])
def test_load_all_2d(loc : str):
    '''
    Loads a 2D plotting config file and validates it against the model

    Parameters
    ------------
    loc: Path of config file, WRT the rx_plotter_data package
    '''
    log.info(f'Loading: {loc}')
    cfg = Plot2DScriptConf.from_package(
        package = _DATA_PKG,
        loc     = loc)

    assert len(cfg.plt.plots_2d) > 0
