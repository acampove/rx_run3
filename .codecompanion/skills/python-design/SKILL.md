---
name       : python-design 
description: Skill used to specify how python projects should be structured
---

# Constants

- If a variable is used once inside a function, do not make it a constant. Constants are:
    - Meant to never change once initialized
    - Used by multiple functions
- These are meant to be used instead of magic numbers or magic strings.
- The constants are meant to be upper case and go at the beggining of the module, before the first class or functions
- The constants shouls start with a leading undescore, unless they are used outside the module.
- Write them as:

```python
_RGXPR : Final[str] = r'brem_(xx\d)_b(\d)_(?:rk|rkst)_(?:ee|mm)_(scale|reso)_flt'
'''Regex for non-fractions'''

_RGXFR : Final[str] = r'(brem|block)_brem_([x012]{3})_b(\d)(_reso)?_flt'
'''Regex for fractions'''
```

i.e. 
    - Use `Final` to declare these variables as constant.
    - Use spaces between constants.
    - Use docstrings explaining what the constant is for.

# Temporary files and directories

- Do not hardcode paths for temporary outputs, e.g. do not do:

```python

tmp_dir = '/tmp/scratch_dir/'
```

Instead use `tmpfile` as in:

```python
from tempfile import TemporaryDirectory

with TemporaryDirectory() as tmp_dir:
    ...
```

# Enums

- Meant to be used when a variable can only adopt a finite number of values.
E.g. if a classifier supports 5 hyperparmaeters, do not use strings to represent them, instead:

```python
class Hyperparameter(StrEnum):
    depth = auto()
    width = auto()
    ...
```

# Inheritance vs composition

- Whenever you find inheritance that could have been composition, let me know, in case we want to refactor.
- Do not use inheritance, use composition, e.g. do not:

```python
class ExtendedModel(BasicModel):
    extension : Extension
```

do:

```python
class ExtendedModel:
    basic_model : BasicModel
    extension   : Extension
```

for both pydantic models and standard classes.

# Containers

- Do not use `zip` if it is possible to create an abstraction that bundles the zipped containers. 
- When using `zip`, ALWAYS use `strict=True`

# Syntax

This project Uses Python 3.13, stick to features specific to 3.13. e.g. 

- Do not use `Union`, use `|`
- Do not use `TypeVar`, use generics as:

```python
class Calculator[Model : GenericModel]:
    ...
```

# Types

- Use type annotations, `Any` is NOT an acceptable annotation.
- Use pyrefly for type checking and Ruff for linting.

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

- Enforce constraints through the use of `Annotated` fields instead of explicit validation whenever possible.

  For example, for a probability, do not use:

  ```python
  class Model(BaseModel):
      ...
      probability: float
      ...
      # Explicit validation of probability
  ```

  Instead, use:

  ```python
  class Model(BaseModel):
      ...
      probability: Annotated[
          float,
          Field(ge=0.0, le=1.0, allow_inf_nan=False),
      ]
      ...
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

# Packages and namespaces 

- Packages should hold an `nit` file that will expose the symbols.
Such that direct imports from the file itself will not happen, but instead:

```python
from package import MyClass
```

which will reduce clutter.

- The exception to this will be when a module in the package imports a symbol from a module in 
the same package. In this case the import should look like:

```python
from .types          import ConstraintMode
from .constraint     import Constraints
from .constraint     import ConstraintND
from .constraint     import Constraint1D
from .imports        import zfit
```

In order to avoid circular imports.

- The `__init__.py` will contain:

```python
import lazy_loader as lazy

__getattr__, __dir__, __all__ = lazy.attach_stub(__name__, __file__)
```

which will ensure that only used modules will be loaded. The LSP will know what symbols are
available through an `__init__.pyi` file, which will contain the traditional entries of an `__init__.pyi`

```python
from .configs             import CompositeYieldConf
from .configs             import YieldsConf
from .exceptions          import MinimizerFailError, ErrorFailError
from .gpu                 import check_for_gpu

from .regular_interpolator import RegularInterpolator

__all__ = [
    'ConstraintType',
    'ConstraintMode',
    'ToyStatistic',
    ... 
```

