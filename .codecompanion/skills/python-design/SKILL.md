---
name       : python-design 
description: Skill used to specify how python projects should be structured
---

# Logging

Every file should have a logger and they are provided by `dmu` as in:

```python
from dmu                     import LogStore

log=LogStore.add_logger('fitter:plot_toys')

```
where 

- The logger should be created just after the imports
- The name should follow the format `{project}:{module_stem_name}`

For tests use:

```python
log=LogStore.add_logger('{project}:test:{module_stem_name}')
```
where the module name is the one been tested

- Always use log messages when doing something in a if statement, e.g.:

```python
if cfg.nthreads > 1:
    EnableImplicitMT(cfg.nthreads)
```

should be replaced with:

```python
if cfg.nthreads > 1:
    log.info(f'Using {cfg.nthreads} cores')
    EnableImplicitMT(cfg.nthreads)
```

Use `debug` for non-critical steps.

# CLIs

- CLIs are meant to have entry points in the `{project}/src/cli.py` module.
This file should look like:

```python
app = typer.Typer(
    help            = __doc__,
    context_settings= {"help_option_names": ["-h", "--help"]})
...
# ----------------------
@app.command()
def make_database(
    log_level : LogLevels = typer.Option(LogLevels.info, '--log_level', '-l', help = 'Logging level'),
    max_size  : int       = typer.Option(-1            , '--max_size' , '-m', help = 'Used to limit number of entries in test runs'),
    component : Component = typer.Option(...           , '--component', '-c', help = 'Sample to make database for'),
    trigger   : Trigger   = typer.Option(...           , '--trigger'  , '-t', help = 'HLT2 trigger'),
    dropped   : list[Cuts]= typer.Option(...           , '--dropped'  , '-d', help = 'List of cuts to drop with respect to full selection')) -> None:
    '''
    Used to slim ROOT files
    '''
    ...
```
- The `cli.py` is an entry point and it should only interact with the underlying tool
which should be implemented elsewhere, i.e. keep all these entry points small.

# Configuration

- The configuration should be specified through `YAML` files.
- These files go into a `data` project, e.g. `src/{project}_data/{kind}/cfg_{xxx}.yaml`
- These configs are meant to be loaded and validated by pydantic models. 

## Pydantic models

- They should always be frozen, use `strict=True` and `extra='forbid'`
- When loaded, they should use `from_json` and `from_package` and when serialized `to_json`.
These methods are made available by the `Serializable` mixin, found in:

```bash
src/dmu/src/dmu/generic/pydantic_mixings.py
```
an example is in the test:

```bash
src/dmu/tests/generic/test_pydantic_mixings.py
```

# Tests
- Every module should correspond to a test file. e.g. if the module is `models.py` there will
be a `tests/test_models.py` where all the classes and functions publicly accessible will be tested.
- If possible use pytest instead of unittest, only pick unittest if pytest cannot be used
- When testing avoid introducing for loops inside the test, prefer parametrizing.
E.g. do not do:

```python
def test_load_all():
    '''
    Loads all 2D config files and validates them against the model
    '''
    for loc in _config_paths():
        log.info(f'Loading: {loc}')
        cfg = Config2D.from_package(
            package = 'rx_plotter_data',
            loc     = loc)

        assert len(cfg.plots_2d) > 0
        assert len(cfg.axes) > 0
```
instead do:

```python
_CONFIG_LOCATIONS : Final[list[str]] = [
    '2d/mass_q2_rk.yaml',
    '2d/mass_q2_rkst.yaml',
    '2d/mass_high_q2.yaml',
    '2d/ep_em_pide_rk.yaml',
    '2d/ep_em_pide_rkst.yaml',
    '2d/ep_em_momentum.yaml',
    '2d/cmb_prc_rk.yaml',
    '2d/cmb_prc_rkst.yaml']
'''Paths, WRT the `rx_plotter_data` package, of all the 2D plot config files'''
# ----------------------
@pytest.mark.parametrize('loc', _CONFIG_LOCATIONS)
def test_load_all(loc : str):
    '''
    Loads a 2D config file and validates it against the model

    Parameters
    ------------
    loc: Path of config file, WRT the `rx_plotter_data` package
    '''
    log.info(f'Loading: {loc}')
    cfg = Config2D.from_package(
        package = 'rx_plotter_data',
        loc     = loc)

    assert len(cfg.plots_2d) > 0
    assert len(cfg.axes) > 0
```

## Testing pydantic models

- When a model is created, it has to be tested
- This should allow the tests to ensure that the yaml files are still compatible with the models.
- The configs are loaded from the yaml files with code like:

```python
cfg_cut = CutflowConf.from_package(package='{data_package}', loc=f'{path}/{in}/{package}/{name}.yaml')
```

the name stems of the yaml files can be accessed with:

```python
from dmu.generic   import available_configs

names = available_configs(package='{data_package}', fpath=f'{path}/{in}/{package}')
```

these names can be used to parametrize the tests
