'''
Module with tests for the 2D plotting config
'''
from dmu        import LogStore
from rx_plotter import Config2D

log=LogStore.add_logger('rx_plotter:test_cfg_2d')
# ----------------------
def _config_paths() -> list[str]:
    '''
    Returns the paths, WRT the `rx_plotter_data` package,
    of all the 2D plot config files
    '''
    return [
        '2d/mass_q2_rk.yaml',
        '2d/mass_q2_rkst.yaml',
        '2d/mass_high_q2.yaml',
        '2d/ep_em_pide_rk.yaml',
        '2d/ep_em_pide_rkst.yaml',
        '2d/ep_em_momentum.yaml',
        '2d/cmb_prc_rk.yaml',
        '2d/cmb_prc_rkst.yaml']
# ----------------------
def test_load_all():
    '''
    Loads all 2D config files and validates them against the model
    '''
    for loc in _config_paths():
        log.info(f'Loading: {loc}')
        cfg = Config2D.from_package(
            package = 'rx_plotter_data',
            loc     = loc)

        assert len(cfg.plots_2d) > 0
        assert len(cfg.axes) > 0
