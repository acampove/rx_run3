'''
This module tests the class ToyMaker
'''
import pytest
import mplhep
import matplotlib.pyplot as plt
import yaml

from typing              import Final
from pathlib             import Path
from importlib.resources import files
from zfit.loss           import ExtendedUnbinnedNLL
from fitter              import ToyPlotter
from fitter              import ToyPlotterConf
from fitter              import ToyMaker
from fitter              import ToyConf
from dmu.stats           import FitResult
from dmu.stats           import FitParameter
from dmu.stats           import Constraints, Constraint1D, ConstraintND
from dmu.stats           import ConstraintAdder
from dmu.stats           import zfit
from dmu.testing         import get_nll
from dmu.generic         import rxran
from dmu                 import LogStore

log=LogStore.add_logger('fitter:test_toymaker')
plt.style.use(mplhep.style.LHCb2)
# ----------------------
def _get_conf(tmp_path : Path) -> ToyPlotterConf:
    '''
    Loads the ToyPlotter configuration from the package data
    '''

    d_conf = yaml.safe_load(
        files('fitter_data').joinpath('tests/toys/toy_plotter_integration.yaml').read_text())
    d_conf['saving']['plt_dir'] = tmp_path / 'toymaker/integration/plots'

    return ToyPlotterConf.model_validate(d_conf, strict=False)

_COLUMNS : Final[list[str]] = ['Parameter', 'Value', 'Error', 'Gen', 'Toy', 'GOF', 'Valid', 'Hash']
# ----------------------
@pytest.fixture(scope='module', autouse=True)
def initialize():
    '''
    This will run before any test
    '''
    LogStore.set_level('dmu:stats:gofcalculator', 30)
    LogStore.set_level('dmu:stats:fitter'       , 20)
    LogStore.set_level('fitter:toy_maker'       , 10)
    LogStore.set_level('fitter:constraint_adder', 10)

    with rxran.seed(value = 42),\
         FitParameter.enforce_naming_convention(value = False):
        yield
# ----------------------
def test_simple(
    monkeypatch,
    tmp_path: Path) -> None:
    '''
    Simplest test of ToyMaker
    '''
    monkeypatch.setenv('ANADIR', str(tmp_path))

    log.info('')
    nll   = get_nll(kind='s+b', suffix = '')

    cfg   = ToyConf.from_package(
        package = 'fitter_data',
        loc     = 'tests/toys/toy_maker.yaml')

    cons  = Constraints[Constraint1D | ConstraintND].from_package(
        package = 'fitter_data',
        loc     = 'tests/fits/constraint_adder.yaml')

    assert isinstance(nll, ExtendedUnbinnedNLL)
    adr_1d = ConstraintAdder[Constraint1D](nll = nll, constraints = cons.one_dim)
    nll    = adr_1d.get_nll()

    adr_nd = ConstraintAdder[ConstraintND](nll = nll, constraints = cons.multi_dim)
    nll    = adr_nd.get_nll()

    minimizer = zfit.minimize.Minuit()
    res = minimizer.minimize(loss = nll)
    res.hesse(name = 'minuit_hesse')

    mkr = ToyMaker(
        nll=nll,
        res=FitResult.from_zfit(res),
        cfg=cfg,
        cns=cons)
    df = mkr.get_parameter_information(name = 'test')

    assert df.columns.to_list() == _COLUMNS

    pars  = nll.get_params()
    assert len(df) == cfg.ntoys * len(pars)

    print(df)
# ----------------------
@pytest.mark.parametrize('ntoys', [100])
def test_integration(
    monkeypatch,
    tmp_path : Path,
    ntoys    : int | None) -> None:
    '''
    Makes toys and then plots using ToyPlotter

    Parameters
    -------------
    tmp_path : Where output plots will go
    ntoys    : Number of toys to override what is in config
    '''
    monkeypatch.setenv('ANADIR', str(tmp_path))

    log.info('')
    nll   = get_nll(kind='s+b', suffix = '')
    assert isinstance(nll, ExtendedUnbinnedNLL)

    cfg = ToyConf.from_package(
        package = 'fitter_data',
        loc     = 'tests/toys/toy_maker.yaml')
    cfg = cfg.model_copy(update = {'ntoys' : ntoys})

    cns = Constraints[Constraint1D | ConstraintND].from_package(
        package = 'fitter_data',
        loc     = 'tests/fits/constraint_adder.yaml')

    adr_1d = ConstraintAdder[Constraint1D](nll = nll, constraints = cns.one_dim)
    nll    = adr_1d.get_nll()

    adr_nd = ConstraintAdder[ConstraintND](nll = nll, constraints = cns.multi_dim)
    nll    = adr_nd.get_nll()

    minimizer = zfit.minimize.Minuit()
    res = minimizer.minimize(loss = nll)
    res.hesse(name = 'minuit_hesse')

    mkr = ToyMaker(
        nll=nll,
        res=FitResult.from_zfit(res),
        cfg=cfg,
        cns=cns)
    df  = mkr.get_parameter_information(name = 'nominal')

    cfg = _get_conf(tmp_path=tmp_path)
    ptr = ToyPlotter(df=df, cfg=cfg)
    ptr.plot()
# ----------------------
