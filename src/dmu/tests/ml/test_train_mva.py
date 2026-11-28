'''
Unit test for Mva class
'''
import pytest
import mplhep
import matplotlib.pyplot as plt
import dmu.testing.utilities as ut

from pathlib import Path

from dmu    import LogStore
from dmu.ml import NoFeatureInfo, TrainMva, TrainMVAConf

log = LogStore.add_logger('dmu:ml:test_train_mva')

plt.style.use(mplhep.style.LHCb2)
# -------------------------------
def _update_output(cfg : TrainMVAConf, tmp_path : Path, name : str) -> TrainMVAConf:
    '''
    Sets the output directories to locations below tmp_path

    cfg     : Training configuration
    tmp_path: Base directory for the outputs, provided by the pytest tmp_path fixture
    name    : Name of the subdirectory where the outputs will be stored
    '''
    saving = cfg.saving.model_copy(update = {'output' : tmp_path / name})

    diagnostics = cfg.diagnostics
    if diagnostics is None:
        log.debug('No diagnostics section found in configuration')
        return cfg.model_copy(update = {'saving' : saving})

    out_dir     = tmp_path / name / 'diagnostics'
    diagnostics = diagnostics.model_copy(update = {'output' : out_dir})

    correlations = diagnostics.correlations
    if correlations is None:
        return cfg.model_copy(update = {'saving' : saving, 'diagnostics' : diagnostics})

    overlay = correlations.target.overlay
    if overlay is None:
        return cfg.model_copy(update = {'saving' : saving, 'diagnostics' : diagnostics})

    saving_ovl   = overlay.saving.model_copy(update = {'plt_dir' : out_dir})
    overlay      = overlay.model_copy(update = {'saving' : saving_ovl})
    target       = correlations.target.model_copy(update = {'overlay' : overlay})
    correlations = correlations.model_copy(update = {'target' : target})
    diagnostics  = diagnostics.model_copy(update = {'correlations' : correlations})

    return cfg.model_copy(update = {'saving' : saving, 'diagnostics' : diagnostics})
# -------------------------------
@pytest.fixture(scope='session', autouse=True)
def initialize():
    '''
    This will run before any test
    '''
    LogStore.set_level('dmu:ml:train_mva', 10)
# -------------------------------
@pytest.mark.parametrize('nfold', [3, 10])
def test_simple(nfold : int, tmp_path : Path):
    '''
    Test a simple training
    '''
    rdf_sig = ut.get_rdf(kind='sig')
    rdf_bkg = ut.get_rdf(kind='bkg')
    cfg     = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva.yaml')
    cfg     = _update_output(cfg = cfg, tmp_path = tmp_path, name = f'train_mva_{nfold:03}')
    cfg     = cfg.model_copy(update = {'training' : cfg.training.model_copy(update = {'nfold' : nfold})})

    obj= TrainMva(sig=rdf_sig, bkg=rdf_bkg, cfg=cfg)
    obj.run()
# -------------------------------
def test_preffix(tmp_path : Path):
    '''
    Tests using prefixes and suffixes in feature names, e.g.:

    preffix.x.suffix
    '''
    rdf_sig = ut.get_rdf(kind='sig', use_preffix=True)
    rdf_bkg = ut.get_rdf(kind='bkg', use_preffix=True)
    cfg     = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva_with_preffix.yaml')
    cfg     = _update_output(cfg = cfg, tmp_path = tmp_path, name = 'preffix')

    obj= TrainMva(sig=rdf_sig, bkg=rdf_bkg, cfg=cfg)
    obj.run()
# -------------------------------
def test_missing_feature_plot(tmp_path : Path):
    '''
    Tests that a feature's plot is missing,
    thus the label corresponding to the feature's name cannot be accessed
    '''
    rdf_sig = ut.get_rdf(kind='sig')
    rdf_bkg = ut.get_rdf(kind='bkg')
    cfg     = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva.yaml')

    plots    = {var_id : plot for var_id, plot in cfg.plotting.features.plots.items() if var_id != 'y'}
    features = cfg.plotting.features.model_copy(update = {'plots' : plots})
    plotting = cfg.plotting.model_copy(update = {'features' : features})

    cfg = _update_output(cfg = cfg, tmp_path = tmp_path, name = 'missing_feature_plot')
    cfg = cfg.model_copy(update = {
            'plotting' : plotting,
            'training' : cfg.training.model_copy(update = {'nfold' : 2})})

    obj= TrainMva(sig=rdf_sig, bkg=rdf_bkg, cfg=cfg)
    with pytest.raises(NoFeatureInfo):
        obj.run()
# -------------------------------
def test_repeated(tmp_path : Path):
    '''
    Tests training when inputs have repeated samples
    '''
    rdf_sig = ut.get_rdf(kind='sig', repeated=True)
    rdf_bkg = ut.get_rdf(kind='bkg')
    cfg     = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva.yaml')
    cfg     = _update_output(cfg = cfg, tmp_path = tmp_path, name = 'repeated')

    obj= TrainMva(sig=rdf_sig, bkg=rdf_bkg, cfg=cfg)
    obj.run()
# -------------------------------
def test_nans(tmp_path : Path):
    '''
    Tests training when inputs have NaNs
    '''
    rdf_sig = ut.get_rdf(kind='sig', columns_with_nans=['x', 'y'])
    rdf_bkg = ut.get_rdf(kind='bkg')
    cfg     = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva.yaml')
    cfg     = _update_output(cfg = cfg, tmp_path = tmp_path, name = 'nans')

    obj= TrainMva(sig=rdf_sig, bkg=rdf_bkg, cfg=cfg)
    obj.run()
# -------------------------------
def test_with_diagnostics(tmp_path : Path):
    '''
    Will add diagnostics plots, for correlations, etc
    '''
    rdf_sig = ut.get_rdf(kind='sig')
    rdf_bkg = ut.get_rdf(kind='bkg')
    cfg     = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva_with_diagnostics.yaml')
    cfg     = _update_output(cfg = cfg, tmp_path = tmp_path, name = 'with_diagnostics')

    obj= TrainMva(sig=rdf_sig, bkg=rdf_bkg, cfg=cfg)
    obj.run()
# -------------------------------
def test_only_diagnostics(tmp_path : Path):
    '''
    Will only run diagnostics with already trained models
    '''
    rdf_sig = ut.get_rdf(kind='sig')
    rdf_bkg = ut.get_rdf(kind='bkg')
    cfg     = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva_with_diagnostics.yaml')
    cfg     = _update_output(cfg = cfg, tmp_path = tmp_path, name = 'only_diagnostics')

    obj= TrainMva(sig=rdf_sig, bkg=rdf_bkg, cfg=cfg)
    obj.run(load_trained=False)

    obj= TrainMva(sig=rdf_sig, bkg=rdf_bkg, cfg=cfg)
    obj.run(load_trained=True)
# -------------------------------
@pytest.mark.parametrize('workers', [1, 10])
@pytest.mark.timeout(300)
@pytest.mark.skip
def test_hyperparameter_optimization(workers : int, tmp_path : Path):
    '''
    This function will test optimizing hyperparameters
    before running the training
    '''
    rdf_sig = ut.get_rdf(kind='sig')
    rdf_bkg = ut.get_rdf(kind='bkg')
    cfg     = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva.yaml')
    cfg     = _update_output(cfg = cfg, tmp_path = tmp_path, name = f'hyp_opt_{workers:02}w')
    cfg     = cfg.model_copy(update = {'training' : cfg.training.model_copy(update = {'nfold' : 10})})

    obj= TrainMva(sig=rdf_sig, bkg=rdf_bkg, cfg=cfg)
    with obj.use(nworkers=workers):
        obj.run(
                opt_ntrial  =10,
                load_trained=False)
# -------------------------------
