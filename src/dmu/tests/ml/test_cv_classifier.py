'''
Module containing unit tests for CVClassifier
'''

import yaml
import numpy
import pytest
import joblib
import pandas  as pnd

from pathlib               import Path
from ROOT.RDF              import RNode
from dmu                   import LogStore
from dmu.ml.configs        import TrainMVAConf
from dmu.ml.cv_classifier  import CVClassifier as cls
from dmu.ml.cv_classifier  import CVSameData

import dmu.testing.utilities as ut

log = LogStore.add_logger('dmu.test.ml.test_cv_classifier')
# -------------------------------------------------
def _add_vars(rdf : RNode, d_def : dict[str,str]) -> RNode:
    for name, expr in d_def.items():
        rdf = rdf.Define(name, expr)

    return rdf
# -------------------------------------------------
def _get_train_input():
    '''
    Will return pandas dataframe with features and list of labels
    made from toy data
    '''
    rdf_sig = ut.get_rdf(kind='sig')
    rdf_bkg = ut.get_rdf(kind='bkg')

    cfg     = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva.yaml')
    dataset = cfg.dataset
    if dataset is None or dataset.define is None:
        raise ValueError('No definitions found in configuration')

    d_def   = dataset.define
    rdf_sig = _add_vars(rdf = rdf_sig, d_def = d_def)
    rdf_bkg = _add_vars(rdf = rdf_bkg, d_def = d_def)

    l_feat_name = cfg.training.features
    d_sig = rdf_sig.AsNumpy(l_feat_name)
    d_bkg = rdf_bkg.AsNumpy(l_feat_name)

    df_sig = pnd.DataFrame(d_sig)
    df_bkg = pnd.DataFrame(d_bkg)

    df_ft  = pnd.concat([df_bkg, df_sig], axis=0)

    nbkg    = len(df_bkg)
    nsig    = len(df_sig)

    l_lab   = [0] * nbkg + [1] * nsig
    arr_lab = numpy.array(l_lab)

    return df_ft, arr_lab
# -------------------------------------------------
@pytest.fixture(scope='session', autouse=True)
def _initialize():
    LogStore.set_level('dmu:ml:CVClassifier', 10)
# -------------------------------------------------
def test_save_load(tmp_path : Path):
    '''
    Used to save and load class
    '''
    cfg   = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva.yaml')

    model      = cls(cfg=cfg)
    model_path = tmp_path / 'save' / 'model.pkl'
    model_path.parent.mkdir(parents = True, exist_ok = True)

    joblib.dump(model, model_path)

    model = joblib.load(model_path)

    print(model)
# -------------------------------------------------
def test_fit(tmp_path : Path):
    '''
    Test model fitting
    '''

    cfg   = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva.yaml')

    df_ft, l_lab = _get_train_input()

    model= cls(cfg=cfg)
    model.fit_model(df_ft, l_lab)

    model_path = tmp_path / 'fit' / 'model.pkl'
    model_path.parent.mkdir(parents = True, exist_ok = True)

    joblib.dump(model, model_path)

    print(model)
# -------------------------------------------------
def test_predict():
    '''
    Will test probability prediction
    '''
    cfg   = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva.yaml')

    df_ft, l_lab = _get_train_input()

    model= cls(cfg=cfg)
    model.fit_model(df_ft, l_lab)

    try:
        _ = model.predict_probability(df_ft)
    except CVSameData:
        pass
# -------------------------------------------------
def test_properties():
    '''
    Will test if properties (hashes/feature names, etc) can be retrieved
    '''

    cfg   = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva.yaml')

    df_ft, l_lab = _get_train_input()

    model= cls(cfg=cfg)
    model.fit_model(df_ft, l_lab)

    l_feat = model.features
    s_hash = model.hashes
    d_cfg  = model.cfg
    nhash  = len(s_hash)

    assert cfg == d_cfg

    log.info(f'Found features: {l_feat}')
    log.info(f'Found hashes: {nhash}')
# -------------------------------------------------
# TODO: this test should not exist anymore, the saving functionality is provided by the
# serializable mixin, which has already been tested
def test_save_config(tmp_path : Path):
    '''
    Test saving of config
    '''

    cfg_inp = TrainMVAConf.from_package(package = 'dmu_data', loc = 'ml/tests/train_mva.yaml')
    df_ft, l_lab = _get_train_input()

    model= cls(cfg=cfg_inp)
    model.fit_model(df_ft, l_lab)

    config_path = tmp_path / 'config.yaml'
    model.save_cfg(path=str(config_path))

    with open(config_path, encoding='utf-8') as ifile:
        cfg_out = yaml.safe_load(ifile)

    assert cfg_inp.model_dump(mode='json') == cfg_out
# -------------------------------------------------
