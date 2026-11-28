'''
Module with tests for the 2D plotting config
'''
import pytest

from typing      import Final
from dmu         import LogStore
from dmu.plotting import Config2D

log=LogStore.add_logger('dmu:plotting:test_config_2d')

_CONFIG_LOCATIONS : Final[list[str]] = [
    'plotting/tests/2d/simple.yaml',
    'plotting/tests/2d/multiple.yaml',
    'plotting/tests/2d/quantile.yaml']
'''Paths, WRT the `dmu_data` package, of the 2D plot config files'''
# ----------------------
@pytest.mark.parametrize('loc', _CONFIG_LOCATIONS)
def test_load_all(loc : str):
    '''
    Loads a 2D config file and validates it against the model

    Parameters
    ------------
    loc: Path of config file, WRT the `dmu_data` package
    '''
    log.info(f'Loading: {loc}')
    cfg = Config2D.from_package(
        package = 'dmu_data',
        loc     = loc)

    assert len(cfg.plots_2d) > 0
    assert len(cfg.axes) > 0
