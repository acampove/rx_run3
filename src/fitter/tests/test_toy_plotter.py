'''
Module with functions meant to test the ToyPlotter class
'''
import math
import mplhep
import matplotlib.pyplot as plt
import logging
import pytest
import numpy
import pandas as pnd
import yaml

from pathlib             import Path
from functools           import lru_cache
from importlib.resources import files
from dmu                 import LogStore
from dmu.plotting        import MissingVariable
from dmu.stats           import ToyStatistic
from fitter              import ToyPlotter, ToyPlotterConf
from fitter              import ParameterInfo, ToySummary

log=LogStore.add_logger('fitter:test_toy_plotter')
plt.style.use(mplhep.style.LHCb2)
# ----------------------
@pytest.fixture(scope='session', autouse=True)
def logs():
    '''
    This will run before any test
    '''
    LogStore.set_level('dmu:plotting:Plotter1D', 10)
# ----------------------
@lru_cache(maxsize=3)
def _get_df(ntoys : int, l_var : tuple[str]) -> pnd.DataFrame:
    '''
    Returns
    ------------------
    dataframe with fake fit parameter information
    '''
    numpy.random.seed(42)
    l_df_var : list[pnd.DataFrame] = []
    for var in l_var:
        df_var              = pnd.DataFrame(columns=['Parameter', 'Value', 'Error', 'Gen', 'Toy', 'GOF', 'Valid'])
        df_var['Parameter'] = ntoys * [var]
        if var != 'b':
            df_var['Gen'      ] = numpy.zeros(ntoys)
            df_var['Value'    ] = numpy.random.normal(loc=0.0, scale=1.0, size=ntoys)
            df_var['Error'    ] = numpy.random.normal(loc=1.0, scale=0.1, size=ntoys)
        else:
            df_var['Gen'      ] = numpy.array(ntoys * [1000])
            df_var['Value'    ] = numpy.random.normal(loc=1000, scale=30, size=ntoys)
            df_var['Error'    ] = numpy.random.normal(loc=  30, scale= 1, size=ntoys)
        df_var['Toy'      ] = numpy.arange(ntoys)

        l_df_var.append(df_var)

    df = pnd.concat(l_df_var)
    df = df.reset_index(drop=True)

    npar = len(l_var)
    for itoy in range(ntoys):
        gof = numpy.random.uniform(low=0, high=1, size=1)
        cnv = numpy.random.choice(a=[True, False], p=[0.95, 0.05], size=1)

        df.loc[df.Toy == itoy,   'GOF'] = npar * [gof] # type: ignore
        df.loc[df.Toy == itoy, 'Valid'] = npar * [cnv] # type: ignore

    df['GOF']   = df['GOF'  ].astype(float)
    df['Valid'] = df['Valid'].astype(bool )

    for numeric in ['Value', 'Error', 'Gen', 'Toy', 'GOF']:
        log.info(f'Checking: {numeric}')
        assert numpy.isfinite(df[numeric]).all()

    df['Hash'] = df['Toy']

    return df
# ----------------------
def _get_conf(tmp_path : Path) -> ToyPlotterConf:
    '''
    Returns
    ------------------
    Configuration for ToyPlotter, with the plot directory redirected to tmp_path
    '''
    d_conf = yaml.safe_load(files('fitter_data').joinpath('tests/toys/toy_plotter.yaml').read_text())
    d_conf['saving']['plt_dir'] = tmp_path / d_conf['saving']['plt_dir']

    return ToyPlotterConf.model_validate(d_conf, strict=False)
# ----------------------
def test_simple(tmp_path : Path) -> None:
    '''
    This is the simplest test of ToyPlotter
    '''
    log.info('')
    df = _get_df(ntoys=1000, l_var=('a', 'b'))
    cfg= _get_conf(tmp_path=tmp_path)

    ptr = ToyPlotter(df=df, cfg=cfg)
    summary = ptr.plot()

    assert math.isclose(summary.root['a_val'].root[ToyStatistic.generated],    0., rel_tol=1e-5)
    assert math.isclose(summary.root['b_val'].root[ToyStatistic.generated], 1000., rel_tol=1e-5)

    assert math.isclose(summary.root['a_val'].root[ToyStatistic.median   ], 0.02530061 , rel_tol=1e-5)
    assert math.isclose(summary.root['b_val'].root[ToyStatistic.median   ], 1000.      , rel_tol=1e-5)

    assert math.isclose(summary.root['a_pul'].root[ToyStatistic.median   ], 0.02455838 , rel_tol=1e-5)
    assert math.isclose(summary.root['b_pul'].root[ToyStatistic.median   ],-0.000249366, rel_tol=1e-5)
# ----------------------
def test_string_representation() -> None:
    '''
    Check the string representation of ToySummary and ParameterInfo
    '''
    log.info('')

    info = ParameterInfo(root={
        ToyStatistic.mean  : 0.123456789,
        ToyStatistic.median: 23456.789   })

    summary = ToySummary(root={
        'a_val' : info,
        'b_val' : info})

    text_info = str(info)
    log.info(f'ParameterInfo:\n{text_info}')

    lines_info = text_info.splitlines()
    assert len(lines_info) == 2
    assert lines_info[0] == 'mean   : 1.2346e-01'
    assert lines_info[1] == 'median : 2.3457e+04'

    text_summary = str(summary)
    log.info(f'ToySummary:\n{text_summary}')

    lines_summary = text_summary.splitlines()
    assert len(lines_summary) == 6
    assert lines_summary[0] == 'a_val:'
    assert lines_summary[1] == '  mean   : 1.2346e-01'
    assert lines_summary[2] == '  median : 2.3457e+04'
    assert lines_summary[3] == 'b_val:'
    assert lines_summary[4] == '  mean   : 1.2346e-01'
    assert lines_summary[5] == '  median : 2.3457e+04'
# ----------------------
def test_missing_variable(caplog : pytest.LogCaptureFixture, tmp_path : Path) -> None:
    '''
    Test that plotter class:

    - Raises re ValueError when variable is missing
    - Shows list of variables found instead
    '''
    log.info('')
    df = _get_df(ntoys=1000, l_var=('c', 'b'))
    cfg= _get_conf(tmp_path=tmp_path)

    logger = LogStore.get_logger(name='fitter:toy_plotter')
    if logger is None:
        raise ValueError('Invalid logger name')
    logger.addHandler(caplog.handler) # pyrefly: ignore

    caplog.set_level(logging.INFO)
    with pytest.raises(MissingVariable):
        ptr= ToyPlotter(df=df, cfg=cfg)
        ptr.plot()
# ----------------------
