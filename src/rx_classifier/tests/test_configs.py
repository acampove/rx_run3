'''
Module with functions testing the configuration models of rx_classifier
'''
import pytest

from pathlib               import Path
from typing                import Final
from dmu.logging.log_store import LogStore
from rx_classifier         import ClassifierConf
from rx_classifier         import DiagnosticsToolConf
from rx_common             import Qsq

log = LogStore.add_logger('rx_classifier:test:configs')

_CLASSIFICATION : Final[list[str]] = [
        'classification/rk/v1/train_cut_bdksee_2024.yaml',
        'classification/rk/v1/train_cut_bukee_2024.yaml']
'''Locations of the classification config files, WRT the rx_classifier_data package'''

_DIAGNOSTICS : Final[list[str]] = ['diagnostics/v1.yaml']
'''Locations of the diagnostics config files, WRT the rx_classifier_data package'''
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
@pytest.mark.parametrize('loc', _CLASSIFICATION)
def test_to_train_mva_conf(loc : str):
    '''
    Checks that the TrainMVAConf can be composed for each q2bin defined in the configuration

    The q2 bins are taken from the configuration itself, which is the only place where
    they are known, as they are not all members of the Qsq enum

    Parameters
    ------------
    loc: Location of the config file, WRT the rx_classifier_data package
    '''
    cfg = ClassifierConf.from_package(package = 'rx_classifier_data', loc = loc)

    assert len(cfg.features) > 0

    for q2bin in cfg.features:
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
@pytest.mark.parametrize('loc', _CLASSIFICATION)
def test_saving_with_version(loc : str, tmp_path : Path):
    '''
    Checks that the VERSION placeholder of the output path is replaced and the path made absolute

    Parameters
    ------------
    loc     : Location of the config file, WRT the rx_classifier_data package
    tmp_path: Temporary directory used in place of ANADIR
    '''
    version     : Final[str] = 'v9'
    placeholder : Final[str] = 'VERSION'
    ana_dir     : Final[str] = 'ana'

    cfg = ClassifierConf.from_package(package = 'rx_classifier_data', loc = loc)

    saving = cfg.saving.with_version(
        version = version,
        q2bin   = Qsq.low,
        ana_dir = tmp_path / ana_dir)

    assert saving.output.is_absolute()
    assert str(tmp_path / ana_dir) in str(saving.output)
    assert version in str(saving.output)
    assert placeholder not in str(saving.output)
# ------------------------------
