'''
Script used to plot mass distributions
'''

import os

import tyro
import mplhep

from pathlib        import Path
from typing         import Final, Annotated
from pydantic       import BaseModel
from ROOT           import RDF, EnableImplicitMT
from dmu            import LogStore, LogLevels
from dmu.generic    import available_configs
from dmu.generic    import utilities as gut
from dmu.plotting   import Config1D, Plotter1D, SavingConf, StatsConf
from rx_common      import Component, Qsq, Trigger
from rx_data        import RDFGetter
from rx_selection   import selection as sel
from .              import CutflowConf

log=LogStore.add_logger('rx_plots:plot_1d')

_ANADIR : Final[Path] = Path(os.environ['ANADIR'])
'''Directory where outputs are stored'''

_DATA_PKG : Final[str] = 'rx_plotter_data'
'''Name of the data package holding the plot configs'''

_CFG_DIR : Final[str] = 'cutflow'
'''Subdirectory of the data package holding the plot configs'''

_CONFIGS : Final[list[str]] = sorted(available_configs(package=_DATA_PKG, fpath=_CFG_DIR))
'''Names of the available plot configs'''

_KIND_CUTFLOW : Final[str] = 'cutflow'
'''Kind of plot where all the cutflow steps are overlayed'''

_KIND_LAST : Final[str] = 'last'
'''Kind of plot where only the last cutflow step is shown'''

_BDT_DUMMY_CUT : Final[str] = 'true'
'''Placeholder for the BDT selection, which is applied progressively when building the cutflow'''

_MASS_VARS : Final[tuple[str, ...]] = ('B_M', 'ecalo_bias_B_M')
'''Variables whose binning is overridden by the mass_binning section of the config'''

_MUON_LOW_EDGE : Final[float] = 5180.
'''Lower edge of the B mass histogram used for muon triggers'''

_SUMW_FORMAT : Final[str] = '\nSum of weights: {}'
'''Format string used to print the sum of weights in the sample labels'''

_LBL_CMB : Final[str] = '$MVA_{{cmb}}$ > {}'
'''Label of the cutflow steps where only the combinatorial BDT is applied'''

_LBL_PRC : Final[str] = '$MVA_{{prc}}$ > {}'
'''Label of the cutflow steps where the prompt BDT is applied on top of the combinatorial one'''

mplhep.style.use('LHCb2')
# ---------------------------------
class Config(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Configuration for the 1D plotting script
    '''
    q2bin   : Annotated[Qsq      , tyro.conf.arg(aliases=['-q'])]
    '''q2 bin for which the plots are produced'''

    config  : Annotated[str, tyro.conf.arg(aliases=['-c'], help=f'Name of settings, one of: {", ".join(_CONFIGS)}')]
    '''Name of settings, e.g. bdt_q2_mass'''

    sample  : Annotated[Component, tyro.conf.arg(aliases=['-s'])]
    '''Name of sample, can use wildcards'''

    trigger : Annotated[Trigger  , tyro.conf.arg(aliases=['-t'])]
    '''Name of trigger'''

    wp      : Annotated[str      , tyro.conf.arg(aliases=['-w'])]
    '''Name of the BDT working point, defined in the wp section of the config'''

    log_lvl : Annotated[LogLevels, tyro.conf.arg(aliases=['-l'])] = LogLevels.info
    '''Logging level'''

    nthreads: Annotated[int      , tyro.conf.arg(aliases=['-n'])] = 1
    '''Number of threads'''
# ---------------------------------
def _set_logs(cfg : Config) -> None:
    '''
    Sets the log level of the modules used by this script

    Parameters
    -------------
    cfg: Configuration holding the log level
    '''
    LogStore.set_level('rx_plots:plot_1d'      , cfg.log_lvl)
    LogStore.set_level('rx_selection:selection', cfg.log_lvl)
    LogStore.set_level('rx_data:rdf_getter'    , cfg.log_lvl)
    LogStore.set_level('dmu:plotting:Plotter1D', cfg.log_lvl)
# ---------------------------------
def _get_selection(cfg : Config) -> dict[str,str]:
    '''
    Builds the selection applied before the BDT cutflow

    Parameters
    -------------
    cfg: Script configuration

    Returns
    -------------
    Dictionary with cut names and expressions
    '''
    d_cut = sel.selection(q2bin=cfg.q2bin, process=cfg.sample, trigger=cfg.trigger)
    d_sel = {str(name) : expr for name, expr in d_cut.items()}
    d_sel['bdt'] = _BDT_DUMMY_CUT

    log.info('Using cuts:')
    for name in d_sel:
        log.info(f'   {name}')

    return d_sel
# ---------------------------------
def _get_plot_cfg(cfg : Config, cfg_cut : CutflowConf) -> Config1D:
    '''
    Builds the plotting configuration from the cutflow config

    Parameters
    -------------
    cfg    : Script configuration
    cfg_cut: Full cutflow configuration

    Returns
    -------------
    Copy of the plotting configuration with:

    - Plotting directory including trigger, sample, q2 bin and working point
    - Selection applied before the BDT cutflow
    - Titles prefixed with the q2 bin
    - Binning of mass variables overridden by the mass_binning section
    '''
    cfg_plt = cfg_cut.plt

    d_bin : dict[str, float | int] = cfg_cut.mass_binning[cfg.q2bin.value]

    sample = cfg.sample.replace('*', 'p')
    plt_dir : Path = cfg_plt.saving.plt_dir
    plt_dir = _ANADIR / plt_dir / cfg.trigger.value / sample / cfg.q2bin.value / cfg.wp

    d_plots = dict(cfg_plt.plots)
    for name, d_plot in d_plots.items():
        title   = f'{cfg.q2bin.value} $q^2$ {d_plot.title or ""}'
        d_plots[name] = d_plot.model_copy(update = {'title' : title})

    for name in _MASS_VARS:
        if name not in d_plots:
            continue

        d_plots[name] = d_plots[name].model_copy(update = {'binning' : d_bin})

    return cfg_plt.model_copy(update = {
        'saving'   : SavingConf(plt_dir = plt_dir),
        'selection': _get_selection(cfg=cfg),
        'plots'    : d_plots})
# ---------------------------------
def _get_last_cfg(cfg_plt : Config1D, cfg : Config) -> Config1D:
    '''
    Builds the configuration for the plot of the last cutflow step

    Parameters
    -------------
    cfg_plt: Plotting configuration
    cfg    : Script configuration

    Returns
    -------------
    Copy of the plotting configuration with:

    - Only the B mass plot kept
    - Name of the output file suffixed with _last
    - Linear y scale
    - Lower edge of the binning adjusted for muon triggers
    - Sum of weights added to the sample labels
    '''
    d_plot  = cfg_plt.plots['B_M']
    binning = d_plot.binning

    if cfg.trigger.is_muon:
        binning = binning.model_copy(update = {'low' : _MUON_LOW_EDGE})

    d_plot = d_plot.model_copy(update = {
        'name'   : f'{d_plot.name}_last',
        'yscale' : 'linear',
        'binning': binning})

    return cfg_plt.model_copy(update = {
        'plots': {'B_M' : d_plot},
        'stats': StatsConf(sumw = _SUMW_FORMAT)})
# ---------------------------------
@gut.timeit
def _get_rdf(cfg : Config) -> RDF.RNode:
    '''
    Returns the RDF of the sample and trigger given in the configuration
    '''
    gtr = RDFGetter(sample=cfg.sample, trigger=cfg.trigger)

    return gtr.get_rdf(per_file=False)
# ---------------------------------
@gut.timeit
def _get_bdt_cutflow_rdf(rdf : RDF.RNode, cfg_cut : CutflowConf, cfg : Config) -> dict[str,RDF.RNode]:
    '''
    Applies the BDT cuts of the working point progressively

    Parameters
    -------------
    rdf    : Input RDF
    cfg_cut: Full cutflow configuration
    cfg    : Script configuration

    Returns
    -------------
    Dictionary with the RDF after each cutflow step
    '''
    d_wp     : dict[str, list[float]] = cfg_cut.wp[cfg.wp]
    l_cmb_wp : list[float]            = d_wp['cmb']
    l_prc_wp : list[float]            = d_wp['prc']

    d_rdf : dict[str, RDF.RNode] = {}
    for cmb in l_cmb_wp:
        rdf = rdf.Filter(f'mva_cmb > {cmb}')
        d_rdf[_LBL_CMB.format(cmb)] = rdf

    for prc in l_prc_wp:
        rdf = rdf.Filter(f'mva_prc > {prc}')
        d_rdf[_LBL_PRC.format(prc)] = rdf

    return d_rdf
# ---------------------------------
def _plot(kind : str, d_rdf : dict[str,RDF.RNode], cfg_plt : Config1D, cfg : Config) -> None:
    '''
    Makes the plot of the given kind

    Parameters
    -------------
    kind   : Kind of plot, either cutflow or last
    d_rdf  : Dictionary with the RDFs to plot
    cfg_plt: Plotting configuration
    cfg    : Script configuration
    '''
    if kind == _KIND_LAST:
        d_rdf   = dict([d_rdf.popitem()])
        cfg_plt = _get_last_cfg(cfg_plt=cfg_plt, cfg=cfg)

    ptr=Plotter1D(d_rdf=d_rdf, cfg=cfg_plt)
    ptr.run()
# ---------------------------------
def main() -> None:
    '''
    Entry point
    '''
    cfg = tyro.cli(Config)
    _set_logs(cfg=cfg)

    if cfg.nthreads > 1:
        EnableImplicitMT(cfg.nthreads)

    gut.TIMER_ON = True

    cfg_cut = CutflowConf.from_package(package=_DATA_PKG, loc=f'{_CFG_DIR}/{cfg.config}.yaml')
    cfg_plt = _get_plot_cfg(cfg=cfg, cfg_cut=cfg_cut)

    rdf   = _get_rdf(cfg=cfg)
    d_rdf = _get_bdt_cutflow_rdf(rdf=rdf, cfg_cut=cfg_cut, cfg=cfg)

    _plot(kind=_KIND_CUTFLOW, d_rdf=d_rdf, cfg_plt=cfg_plt, cfg=cfg)
    _plot(kind=_KIND_LAST   , d_rdf=d_rdf, cfg_plt=cfg_plt, cfg=cfg)
# ---------------------------------
if __name__ == '__main__':
    main()
