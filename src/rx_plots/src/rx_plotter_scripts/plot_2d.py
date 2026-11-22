'''
Script used to plot mass distributions
'''
import os
import tyro
import mplhep

from contextlib    import ExitStack
from pydantic      import BaseModel
from dmu.plotting  import Plotter2D, Config2D
from dmu.generic   import available_configs
from dmu           import LogStore, LogLevels
from ROOT          import EnableImplicitMT
from pathlib       import Path
from typing        import Final, Annotated
from rx_selection  import selection as sel
from rx_data       import RDFGetter
from rx_common     import Component, Qsq, Trigger, Cuts
from .             import Plot2DScriptConf

log=LogStore.add_logger('rx_plots:plot_2d')

_ANADIR   : Final[Path] = Path(os.environ['ANADIR'])
'''Directory where input data and outputs are'''

_DATA_PKG : Final[str]  = 'rx_plotter_data'
'''Name of the data package holding the 2D plot configs'''

_CFG_DIR  : Final[str] = '2d'
'''Subdirectory of the data package holding the 2D plot configs'''

_CONFIGS : Final[list[str]] = sorted(available_configs(package=_DATA_PKG, fpath=_CFG_DIR))
'''Names of the available 2D plot configs'''

mplhep.style.use('LHCb2')
# ---------------------------------
class Config(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Configuration for the 2D plotting script
    '''
    q2bin   : Annotated[Qsq      , tyro.conf.arg(aliases=['-q'])]
    '''q2 bin for which the plots are produced'''

    config  : Annotated[str, tyro.conf.arg(aliases=['-c'], help=f'Name of settings, one of: {", ".join(_CONFIGS)}')]
    '''Name of settings, e.g. mass_q2_rk'''

    sample  : Annotated[Component, tyro.conf.arg(aliases=['-s'])]
    '''Name of sample, can use wildcards'''

    trigger : Annotated[Trigger  , tyro.conf.arg(aliases=['-t'])]
    '''Name of trigger'''

    log_lvl : Annotated[LogLevels, tyro.conf.arg(aliases=['-l'])] = LogLevels.info
    '''Logging level'''

    nthreads: Annotated[int      , tyro.conf.arg(aliases=['-n'])] = 1
    '''Number of threads'''
# ---------------------------------
def _set_logs(cfg : Config) -> None:
    '''
    Parameters
    -------------
    cfg: Configuration holding the log level
    '''
    LogStore.set_level('rx_plots:plot_2d'      , cfg.log_lvl)
    LogStore.set_level('rx_selection:selection', cfg.log_lvl)
    LogStore.set_level('rx_data:rdf_getter'    , cfg.log_lvl)
    LogStore.set_level('dmu:plotting:Plotter2D', cfg.log_lvl)
    LogStore.set_level('dmu:plotting:Plotter'  , cfg.log_lvl)
# ---------------------------------
def _override_output(cfg_plt : Config2D, cfg : Config) -> Config2D:
    '''
    Parameters
    ---------------
    cfg_plt: Plotting configuration
    cfg    : Script configuration

    Returns
    ---------------
    This method returns a copy of the plotting configuration with:

    - Plotting directory overriden
    - Name of output file overriden
    '''
    plt_dir = cfg_plt.saving.plt_dir
    plt_dir = f'{_ANADIR}/{plt_dir}/{cfg.sample}/{cfg.trigger.value}'

    plots_2d = [
        plot.model_copy(update = {'name' : f'{plot.name}_{cfg.q2bin}'})
        for plot in cfg_plt.plots_2d]

    return cfg_plt.model_copy(update = {
        'saving'  : cfg_plt.saving.model_copy(update = {'plt_dir' : plt_dir}),
        'plots_2d': plots_2d})
# ---------------------------------
def main() -> None:
    '''
    Script starts here
    '''
    cfg = tyro.cli(Config)
    _set_logs(cfg=cfg)

    if cfg.nthreads > 1:
        log.info(f'Using {cfg.nthreads} threads')
        EnableImplicitMT(cfg.nthreads)

    cfg_scr = Plot2DScriptConf.from_package(
        package = _DATA_PKG,
        loc     = f'{_CFG_DIR}/{cfg.config}.yaml')
    cfg_plt = cfg_scr.plt
    cfg_plt = _override_output(cfg_plt=cfg_plt, cfg=cfg)

    d_sel : dict[Cuts, str] = {
        Cuts(name) : expr for name, expr in cfg_scr.selection.items()}

    ctx_1 = RDFGetter.custom_columns(columns = cfg_scr.definitions)
    ctx_2 = sel.custom_selection(d_sel = d_sel)
    with ExitStack() as stack:
        stack.enter_context(ctx_1)
        stack.enter_context(ctx_2)

        gtr = RDFGetter(sample=cfg.sample, trigger=cfg.trigger)
        rdf = gtr.get_rdf(per_file=False)

        rdf = sel.apply_full_selection(
            process  = cfg.sample,
            trigger  = cfg.trigger,
            q2bin    = cfg.q2bin,
            out_path = Path(cfg_plt.saving.plt_dir),
            rdf      = rdf)

        ptr=Plotter2D(rdf=rdf, cfg=cfg_plt)
        ptr.run()
# ---------------------------------
if __name__ == '__main__':
    main()
