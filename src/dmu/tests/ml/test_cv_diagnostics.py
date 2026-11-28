'''
Module with functions testing CVDiagnostics class
'''
import mplhep
import pytest
import matplotlib.pyplot     as plt

from pathlib     import Path
from dmu         import LogStore
from dmu.ml      import CVDiagnostics, CVDiagnosticsConf
from dmu.testing import utilities as ut

log = LogStore.add_logger('dmu:ml:test_cv_diagnostics')
# -------------------------------
def _update_output(
    cfg      : CVDiagnosticsConf,
    tmp_path : Path,
    name     : str) -> CVDiagnosticsConf:
    '''
    Sets the output directories to locations below tmp_path

    cfg     : Diagnostics configuration
    tmp_path: Base directory for the outputs, provided by the pytest tmp_path fixture
    name    : Name of the subdirectory where the outputs will be stored
    '''
    cfg = cfg.model_copy(update = {'output' : tmp_path / name})

    overlay = cfg.correlations.target.overlay
    if overlay is None:
        log.debug('No overlay section found in configuration')
        return cfg

    saving       = overlay.saving.model_copy(update = {'plt_dir' : tmp_path / name})
    overlay      = overlay.model_copy(update = {'saving' : saving})
    target       = cfg.correlations.target.model_copy(update = {'overlay' : overlay})
    correlations = cfg.correlations.model_copy(update = {'target' : target})

    return cfg.model_copy(update = {'correlations' : correlations})
# -------------------------------
@pytest.fixture(scope='session', autouse=True)
def _initialize():
    plt.style.use(mplhep.style.LHCb2)
    LogStore.set_level('dmu:ml:cv_diagnostics', 10)
# -------------------------------
def test_score_from_model(tmp_path : Path):
    '''
    Measures correlations between target and features + score
    where the score is calculated from the model
    '''

    rdf_sig = ut.get_rdf(kind='sig')
    rdf_bkg = ut.get_rdf(kind='bkg')

    l_model, _ = ut.get_models(rdf_sig, rdf_bkg, out_dir=tmp_path)
    rdf        = ut.get_rdf(kind='sig')
    cfg        = CVDiagnosticsConf.from_package(package = 'dmu_data', loc = 'ml/tests/diagnostics_from_model.yaml')
    cfg        = _update_output(cfg = cfg, tmp_path = tmp_path, name = 'from_model')

    cvd = CVDiagnostics(models=l_model, rdf=rdf, cfg=cfg)
    cvd.run()
# -------------------------------
def test_score_from_rdf(tmp_path : Path):
    '''
    Measures correlations between target and features + score
    where the score comes from the dataframe
    '''

    rdf_sig = ut.get_rdf(kind='sig')
    rdf_bkg = ut.get_rdf(kind='bkg')

    l_model, _ = ut.get_models(rdf_sig, rdf_bkg, out_dir=tmp_path)
    rdf        = ut.get_rdf(kind='sig')
    cfg        = CVDiagnosticsConf.from_package(package = 'dmu_data', loc = 'ml/tests/diagnostics_from_file.yaml')
    cfg        = _update_output(cfg = cfg, tmp_path = tmp_path, name = 'from_rdf')

    cvd     = CVDiagnostics(models=l_model, rdf=rdf, cfg=cfg)
    cvd.run()
# -------------------------------
def test_multiple_methods(tmp_path : Path):
    '''
    Measures correlations between target and features + score
    using multiple methods
    '''

    rdf_sig = ut.get_rdf(kind='sig')
    rdf_bkg = ut.get_rdf(kind='bkg')

    l_model, _ = ut.get_models(rdf_sig, rdf_bkg, out_dir=tmp_path)
    rdf        = ut.get_rdf(kind='sig')
    cfg        = CVDiagnosticsConf.from_package(package = 'dmu_data', loc = 'ml/tests/diagnostics_multiple_methods.yaml')
    cfg        = _update_output(cfg = cfg, tmp_path = tmp_path, name = 'multiple_methods')

    cvd     = CVDiagnostics(models=l_model, rdf=rdf, cfg=cfg)
    cvd.run()
# -------------------------------
def test_overlay(tmp_path : Path):
    '''
    Measures correlations between target and features + score
    Also dumps overlay of target (e.g. mass) under different cuts on score
    '''

    rdf_sig = ut.get_rdf(kind='sig')
    rdf_bkg = ut.get_rdf(kind='bkg')

    l_model, _ = ut.get_models(rdf_sig, rdf_bkg, out_dir=tmp_path)
    rdf        = ut.get_rdf(kind='sig')
    cfg        = CVDiagnosticsConf.from_package(package = 'dmu_data', loc = 'ml/tests/diagnostics_overlay.yaml')
    cfg        = _update_output(cfg = cfg, tmp_path = tmp_path, name = 'overlay')

    cvd     = CVDiagnostics(models=l_model, rdf=rdf, cfg=cfg)
    cvd.run()
# -------------------------------
