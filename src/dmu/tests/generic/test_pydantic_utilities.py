'''
Tests for available_configs
'''
import pytest

from types         import SimpleNamespace
from unittest.mock import MagicMock
from dmu.generic   import available_configs
# ---------------------------------
def _fake_entry(name : str) -> SimpleNamespace:
    '''
    Parameters
    -------------
    name: File name of the fake directory entry

    Returns
    -------------
    Object exposing only `.name`, which is all available_configs uses
    '''
    return SimpleNamespace(name=name)
# ---------------------------------
@pytest.fixture
def mock_files(monkeypatch : pytest.MonkeyPatch) -> MagicMock:
    '''
    Replaces importlib.resources.files with a mock

    Returns
    -------------
    The mock returned by `files(package)`, so that tests can set the
    directory content with `mock.joinpath.return_value.iterdir.return_value`
    '''
    pkg   = MagicMock(name='package')
    files = MagicMock(name='files', return_value=pkg)

    monkeypatch.setattr('importlib.resources.files', files)

    pkg.files_mock = files # Used to check the call arguments

    return pkg
# ---------------------------------
def _set_content(pkg : MagicMock, names : list[str]) -> None:
    '''
    Parameters
    -------------
    pkg  : Mock package from the fixture
    names: File names the fake directory should contain
    '''
    pkg.joinpath.return_value.iterdir.return_value = [_fake_entry(name) for name in names]
# ---------------------------------
def test_strips_extension_and_sorts(mock_files : MagicMock) -> None:
    '''
    Names come back without `.yaml` and in alphabetical order
    '''
    _set_content(mock_files, ['mass_q2_rx.yaml', 'a_config.yaml', 'mass_q2_rk.yaml'])

    result = available_configs(package='some_pkg', fpath='2d')

    assert result == ['a_config', 'mass_q2_rk', 'mass_q2_rx']
# ---------------------------------
def test_ignores_non_yaml(mock_files : MagicMock) -> None:
    '''
    Files without the `.yaml` suffix are skipped, including those
    that only contain `yaml` somewhere in the name
    '''
    _set_content(
        mock_files,
        ['good.yaml', 'readme.md', '__init__.py', 'bad.yaml.bak', 'yaml_notes.txt'])

    result = available_configs(package='some_pkg', fpath='2d')

    assert result == ['good']
# ---------------------------------
def test_empty_directory(mock_files : MagicMock) -> None:
    '''
    Directory with no entries gives an empty list
    '''
    _set_content(mock_files, [])

    assert available_configs(package='some_pkg', fpath='2d') == []
# ---------------------------------
def test_no_yaml_files(mock_files : MagicMock) -> None:
    '''
    Directory with entries but no yaml files gives an empty list
    '''
    _set_content(mock_files, ['a.txt', 'b.py'])

    assert available_configs(package='some_pkg', fpath='2d') == []
# ---------------------------------
def test_only_one_suffix_removed(mock_files : MagicMock) -> None:
    '''
    Only the trailing `.yaml` is removed, not every occurrence
    '''
    _set_content(mock_files, ['a.yaml.yaml'])

    assert available_configs(package='some_pkg', fpath='2d') == ['a.yaml']
# ---------------------------------
def test_arguments_forwarded(mock_files : MagicMock) -> None:
    '''
    The package is passed to `files` and the subdirectory to `joinpath`
    '''
    _set_content(mock_files, ['a.yaml'])

    available_configs(package='some_pkg', fpath='2d')

    mock_files.files_mock.assert_called_once_with('some_pkg')
    mock_files.joinpath.assert_called_once_with('2d')
# ---------------------------------
def test_default_fpath(mock_files : MagicMock) -> None:
    '''
    Without `fpath` the package root (`.`) is scanned
    '''
    _set_content(mock_files, ['a.yaml'])

    available_configs(package='some_pkg')

    mock_files.joinpath.assert_called_once_with('.')
# ---------------------------------
def test_missing_directory_propagates(mock_files : MagicMock) -> None:
    '''
    Errors from iterating a missing directory are not swallowed
    '''
    mock_files.joinpath.return_value.iterdir.side_effect = FileNotFoundError

    with pytest.raises(FileNotFoundError):
        available_configs(package='some_pkg', fpath='missing')
