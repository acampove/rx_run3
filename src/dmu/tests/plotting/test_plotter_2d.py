'''
Module containing tests for 2D plotter class
'''
import mplhep
import numpy
import pytest
import matplotlib.pyplot as plt

from pathlib    import Path
from ROOT       import RDF
from dmu        import LogStore
from dmu.plotting import Config2D, Axis2DConf, SavingConf, GenericConf, Plotter2D, Plot2DConf, BinningConf

#---------------------------------------
@pytest.fixture(scope='session', autouse=True)
def _initialize():
    '''
    This needs to be ran before any test
    '''
    plt.style.use(mplhep.style.LHCb2)

    LogStore.set_level('dmu:plotting:Plotter2D', 10)
#---------------------------------------
def _get_rdf(kind : str, nentries : int = 10_000):
    '''
    kind (str): "class A" or "class B", equivalent to data or mc, but general
    '''
    d_data = {}
    if   kind == 'class A':
        d_data['x'] = numpy.random.normal(0, 1, size=nentries)
        d_data['y'] = numpy.random.normal(0, 2, size=nentries)
    elif kind == 'class B':
        d_data['x'] = numpy.random.normal(1, 1, size=nentries)
        d_data['y'] = numpy.random.normal(1, 2, size=nentries)
    else:
        raise ValueError(f'Invalid class: {kind}')

    d_data['weights'] = numpy.random.normal(0.5, 0.1, size=nentries)
    rdf = RDF.FromNumpy(d_data)

    return rdf
#---------------------------------------
def _get_cfg(plt_dir : Path) -> Config2D:
    '''
    Returns a config where every column used by the plots is already present
    in the dataframe, with no selection nor definitions, as the plotter is
    expected to only plot
    '''
    return Config2D(
        saving   = SavingConf(plt_dir = plt_dir),
        general  = GenericConf(size = (20, 10)),
        plots_2d = [
            Plot2DConf(varx='x', vary='y', wgt='weights', name='xy_wgt_lin', log=False),
            Plot2DConf(varx='x', vary='y', wgt='weights', name='xy_wgt_log', log=True),
            Plot2DConf(varx='x', vary='y', wgt=None,      name='xy_raw_lin', log=False),
            Plot2DConf(varx='x', vary='y', wgt=None,      name='xy_raw_log', log=True)],
        axes     = {
            'x' : Axis2DConf(binning = BinningConf(low=-3.0, high=3.0, n_bins=40), label='x'),
            'y' : Axis2DConf(binning = BinningConf(low=-5.0, high=8.0, n_bins=40), label='y')})
#---------------------------------------
def test_simple(tmp_path : Path):
    '''
    Tests for 2D plots
    '''
    rdf = _get_rdf(kind='class A', nentries=10_000)
    cfg = _get_cfg(plt_dir = tmp_path)

    ptr=Plotter2D(rdf=rdf, cfg=cfg)
    ptr.run()
#---------------------------------------
def test_empty_log(tmp_path : Path):
    '''
    Tests plotting an empty dataset with log scale
    '''
    rdf = _get_rdf(kind='class A', nentries = 10)
    rdf = rdf.Filter('x!=x')

    cfg = _get_cfg(plt_dir = tmp_path)

    ptr=Plotter2D(rdf=rdf, cfg=cfg)
    ptr.run()
