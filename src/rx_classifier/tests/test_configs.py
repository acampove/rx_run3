'''
Module with functions testing the configuration models of rx_classifier
'''
import pytest

from typing                import Final
from dmu.logging.log_store import LogStore
from rx_classifier         import ClassifierConf
from rx_classifier         import DiagnosticsToolConf

log = LogStore.add_logger('rx_classifier:test:configs')

_CLASSIFICATION : Final[list[str]] = [
        'classification/rk/v1/train_cut_bdksee_2024.yaml',
        'classification/rk/v1/train_cut_bukee_2024.yaml']
'''Locations of the classification config files, WRT the rx_classifier_data package'''

_DIAGNOSTICS : Final[list[str]] = ['diagnostics/v1.yaml']
'''Locations of the diagnostics config files, WRT the rx_classifier_data package'''

_Q2BINS : Final[list[str]] = ['low', 'central', 'jpsi', 'psi2S', 'high']
'''q2 bins accepted by the training script'''
# ------------------------------
@pytest.mark.parametrize('loc', _CLASSIFICATION)
def test_classification_conf(loc : str):
    '''
    Loads a classification config file and validates it against the ClassifierConf model

    Parameters
    ------------
    loc: Location of the config file, WRT the rx_classifier_data package
    '''
    cfg = ClassifierConf.from_package(package = 'rx_classifier_data', loc = loc)

    assert len(cfg.features) > 0
# ------------------------------
@pytest.mark.parametrize('q2bin', _Q2BINS)
@pytest.mark.parametrize('loc', _CLASSIFICATION)
def test_to_train_mva_conf(loc : str, q2bin : str):
    '''
    Checks that the TrainMVAConf can be composed for each q2bin

    Parameters
    ------------
    loc  : Location of the config file, WRT the rx_classifier_data package
    q2bin: q2 bin used to select the features and hyperparameters
    '''
    cfg     = ClassifierConf.from_package(package = 'rx_classifier_data', loc = loc)
    cfg_mva = cfg.to_train_mva_conf(q2bin = q2bin)

    assert len(cfg_mva.training.features) > 0
    assert len(cfg_mva.training.hyper) > 0
# ------------------------------
@pytest.mark.parametrize('loc', _DIAGNOSTICS)
def test_diagnostics_conf(loc : str):
    '''
    Loads a diagnostics config file and validates it against the DiagnosticsToolConf model

    Parameters
    ------------
    loc: Location of the config file, WRT the rx_classifier_data package
    '''
    cfg = DiagnosticsToolConf.from_package(package = 'rx_classifier_data', loc = loc)

    assert len(cfg.samples) > 0
# ------------------------------
