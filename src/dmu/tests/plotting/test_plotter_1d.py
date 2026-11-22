'''
Unit test for plotter class in dmu.plotting
'''
import pytest
import matplotlib.pyplot as plt
import yaml
import numpy
import mplhep

from importlib.resources     import files
from pathlib                 import Path
from ROOT                    import RDF
from dmu.plotting.config     import Config1D
from dmu.plotting.plotter_1d import Plotter1D as Plotter
from dmu.logging.log_store   import LogStore

log = LogStore.add_logger('dmu:plotting:test_plotter_1d')
#---------------------------------------
@pytest.fixture(scope='session', autouse=True)
def initialize():
    '''
    This will be ran before any test
    '''
    plt.style.use(mplhep.style.LHCb2)

    LogStore.set_level('dmu:plotting:Plotter1D', 10)
#---------------------------------------
def _get_rdf(
    kind     : str,
    test     : str      = 'standard',
    nentries : int|None = None) -> RDF.RNode:
    '''
    kind (str): "class A" or "class B", equivalent to data or mc, but general
    test (str): Identifies specific test
    nentries  : Number of entries to use in dataframe
    '''
    if nentries is not None:
        pass
    elif test == 'high_stat':
        nentries = 1_000_000
    elif test == 'standard':
        nentries =   100_000
    else:
        raise ValueError(f'Invalid kind of test: {test}')

    data : dict[str, numpy.ndarray] = {}
    if   kind == 'errors':
        data['x_err'] = numpy.random.chisquare(df=4, size=nentries)
        data['x_unc'] = numpy.random.poisson(lam=50, size=nentries)
    elif kind == 'pull':
        data['x_pul'] = numpy.random.normal(0, 1, size=nentries)
        data['y_pul'] = numpy.random.normal(0, 1, size=nentries)
    elif kind == 'class A':
        data['x'] = numpy.random.normal(0, 1, size=nentries)
        data['y'] = numpy.random.normal(0, 2, size=nentries)
    elif kind == 'class B':
        data['x'] = numpy.random.normal(1, 1, size=nentries)
        data['y'] = numpy.random.normal(1, 2, size=nentries)
    elif kind == 'class C':
        data['x'] = numpy.random.uniform(-10, +10, size=nentries)
        data['y'] = numpy.random.uniform(-10, +10, size=nentries)
    else:
        raise ValueError(f'Invalid class: {kind}')

    data['weights'] = numpy.random.normal(0.5, 0.1, size=nentries)
    rdf = RDF.FromNumpy(data)

    return rdf
#---------------------------------------
def _load_config(test : str, out_dir : Path) -> Config1D:
    '''
    test (str): Identifies specific test
    '''

    cfg_path = files('dmu_data').joinpath(f'plotting/tests/{test}.yaml')
    cfg_path = str(cfg_path)
    with open(cfg_path, encoding='utf-8') as ifile:
        cfg = yaml.safe_load(ifile)

    cfg['saving']['plt_dir'] = str(out_dir)

    return Config1D.model_validate(cfg, strict=False)
#---------------------------------------
def test_simple(tmp_path : Path):
    '''
    Minimal test
    '''
    d_rdf =  { kind : _get_rdf(kind=kind) for kind in ['class A', 'class B'] }

    cfg_dat = _load_config(test='simple',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_pydantic_conf(tmp_path : Path):
    '''
    Testing config built in Python, from pydantic models
    '''
    d_rdf   =  { kind : _get_rdf(kind=kind) for kind in ['class A', 'class B'] }
    cfg_dat = _load_config(test='simple',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_line(tmp_path : Path):
    '''
    Tests config that places lines on figure
    '''
    d_rdf =  { kind : _get_rdf(kind=kind) for kind in ['class A', 'class B'] }

    cfg_dat = _load_config(test='line',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_styling(tmp_path : Path):
    '''
    Change style of histogram plots
    '''
    d_rdf   =  { kind : _get_rdf(kind=kind) for kind in ['class A', 'class B'] }
    cfg_dat = _load_config(test='styling',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_high_stat(tmp_path : Path):
    '''
    Test for large datasets
    '''
    d_rdf =  { kind : _get_rdf(kind=kind, test='high_stat') for kind in ['class A', 'class B'] }

    cfg_dat = _load_config(test='high_stat',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_no_bounds(tmp_path : Path):
    '''
    Test for case where plot bounds are not explicitly passed
    '''
    d_rdf =  { kind : _get_rdf(kind=kind) for kind in ['class A', 'class B'] }

    cfg_dat = _load_config(test='no_bounds',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_fig_size(tmp_path : Path):
    '''
    Test for fig size setting
    '''
    d_rdf =  { kind : _get_rdf(kind=kind) for kind in ['class A', 'class B'] }

    cfg_dat = _load_config(test='fig_size',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_title(tmp_path : Path):
    '''
    Test for title
    '''
    d_rdf =  { kind : _get_rdf(kind=kind) for kind in ['class A', 'class B'] }

    cfg_dat = _load_config(test='title',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_weights(tmp_path : Path):
    '''
    Tests plotting with weights
    '''
    d_rdf =  { kind : _get_rdf(kind=kind) for kind in ['class A', 'class B'] }

    cfg_dat = _load_config(test='weights',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_name(tmp_path : Path):
    '''
    Testing the use of the name key, to name PNG files
    '''
    d_rdf =  { kind : _get_rdf(kind=kind) for kind in ['class A', 'class B'] }

    cfg_dat = _load_config(test='name',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_normalized(tmp_path : Path):
    '''
    Will test the plot of normalized histograms
    '''
    d_rdf =  { kind : _get_rdf(kind=kind) for kind in ['class A', 'class B'] }

    cfg_dat = _load_config(test='normalized',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_legend(tmp_path : Path):
    '''
    Tests legend options
    '''
    d_rdf =  { kind : _get_rdf(kind=kind) for kind in ['class A', 'class B'] }

    cfg_dat = _load_config(test='legend',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_plugin_fwhm(tmp_path : Path):
    '''
    Will test fwhm plugin
    '''
    log.info('')
    d_rdf   =  { kind : _get_rdf(kind=kind) for kind in ['class A', 'class B'] }
    cfg_dat = _load_config(test='plug_fwhm',  out_dir = tmp_path)
    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_plugin_stats(tmp_path : Path):
    '''
    Will test stats plugin
    '''
    log.info('')
    d_rdf   =  { kind : _get_rdf(kind=kind) for kind in ['class A', 'class B', 'class C'] }
    cfg_dat = _load_config(test='plug_stats',  out_dir = tmp_path)
    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_pull_plugin(tmp_path : Path):
    '''
    Test plotting of pull distributions
    '''
    d_rdf   =  { kind : _get_rdf(kind=kind, ) for kind in ['pull'] }
    cfg_dat = _load_config(test='pulls',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
def test_errors_plugin(tmp_path : Path):
    '''
    Test plotting of pull distributions
    '''
    d_rdf   =  { kind : _get_rdf(kind=kind, ) for kind in ['errors'] }
    cfg_dat = _load_config(test='errors',  out_dir = tmp_path)

    ptr=Plotter(d_rdf=d_rdf, cfg=cfg_dat)
    ptr.run()
#---------------------------------------
