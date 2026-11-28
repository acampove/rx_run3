---
name       : python-formatting
description: Python formatting and coding conventions for this project.
---

# Placement

- Place things that belong together, together, e.g. do not do:

```python
output = _with_version(
    path    = str(self.output),
    version = version,
    q2bin   = q2bin,
    ana_dir = ana_dir)

overlay = correlations.target.overlay
if overlay is not None:
    overlay      = overlay.with_version(version = version, q2bin = q2bin, ana_dir = ana_dir)
    target       = correlations.target.model_copy(update = {'overlay' : overlay})
    correlations = correlations.model_copy(update = {'target' : target})

return self.model_copy(update = {
    'output'       : output,
    'correlations' : correlations})
```

instead do:

```python
overlay = correlations.target.overlay
if overlay is not None:
    overlay      = overlay.with_version(version = version, q2bin = q2bin, ana_dir = ana_dir)
    target       = correlations.target.model_copy(update = {'overlay' : overlay})
    correlations = correlations.model_copy(update = {'target' : target})

output = _with_version(
    path    = str(self.output),
    version = version,
    q2bin   = q2bin,
    ana_dir = ana_dir)

return self.model_copy(update = {
    'output'       : output,
    'correlations' : correlations})
```

here output is needed before the last `model_copy` and should be created just before the place where it is needed.
# Split code

- Do not pack too many actions in a single line, do not do:

```python
return SavingConf(output = _with_version(path = self.output, version = version, q2bin = q2bin, ana_dir = ana_dir))
```

do:

```python
output = _with_version(
    path    = self.output, 
    q2bin   = q2bin, 
    version = version, 
    ana_dir = ana_dir)

cfg    = SavingConf(output = output)

return cfg
```

# Paths

- Paths should always use `Path` instead of `str`.
- When concatenating paths do:

```python
path / 'string' / 'file.txt'
```

don't do:

```python
f'{path}/string/file.txt'
```

# Functions

## Arguments

- When writting functions, avoid using more than four arguments.
- When more than two arguments are present, use multiple lines, e.g.:

```python
def fun(
    arg1 : int,
    arg2 : int,
    arg3 : int,
    ...
)
```

`self`, `cls`, etc are meant to be treated as another argument.

# Enums

## StrEnum

- When using these use `auto` unless instructed otherwise, e.g. do:

```python
class Particles(StrEnum):
    proton   = auto()
    electron = auto()
    neutron  = auto()
```


# Type annotations
- Always use type annotations both for arguments and return values.
- Use annotations for container declarations, e.g.

```python
names : list[str] = ['a', 'b']
```

# Loops

- Always prefer early returns, e.g. do: 

```python
    for name in _MASS_VARS:
        if name not in d_plots:
            continue

        d_plots[name] = d_plots[name].model_copy(update = {'binning' : d_bin})

```

instead of:

```python
    for name in _MASS_VARS:
        if name in d_plots:
            d_plots[name] = d_plots[name].model_copy(update = {'binning' : d_bin})

```

To avoid excessive nesting and improve readability

# Constants

- The constants should be just before the methods and classes.

# Naming

- Use the python recommendations for variables, classes, etc.
- Whenever you find dictionaries named as `d_{string}`, rename by:
    - Drop `d_`
    - Use instead a meaningful name, e.g. `entries`, `rows`, etc
The prefix was meant to denote a dictionary, which is not necessary now that we use an LSP
- Follow the same approach with:
    - `l_` for lists
    - `t_` for tuples 
    - `v_` for vectors
    - `s_` for sets 

# Context managers

When using more than one context manager, use `ExitStack`, e.g.

```python
ctx_1 = UnpackerModel.package(name = 'fitter_data')
ctx_2 = DataPreprocessor.use_database()

with ExitStack() as stack:
    stack.enter_context(ctx_1)
    stack.enter_context(ctx_2)
```

# Spaces and alignment

The following instructions are meant to improve readability of generated code.

- Use four spaces for indentation, e.g. do:

```python
gut.dump_json(
    data      = cuts,
    exists_ok = True,
    path      = f'{out_dir}/selection_{kind}_{sample}.yaml')
```

instead of:

```python
gut.dump_json(
        data      = cuts,
        exists_ok = True,
        path      = f'{out_dir}/selection_{kind}_{sample}.yaml')
```

- For docstrings indent with for spaces too, do:

```python
def _save_selection(
    cuts   : dict[str, str],
    sample : Component,
    kind   : str,
    cfg    : ClassifierConf) -> None:
    '''
    Saves the selection used to create one training sample

    cuts  : Selection used to create training sample
    sample: Sample name, e.g. Bu_Kee_eq_btosllball05_DPC
    kind  : E.g. bkg, sig
    cfg   : Configuration of the training
    '''
```

instead of:

```python
def _save_selection(
        cuts   : dict[str, str],
        sample : Component,
        kind   : str,
        cfg    : ClassifierConf) -> None:
    '''
    Saves the selection used to create one training sample

    cuts  : Selection used to create training sample
    sample: Sample name, e.g. Bu_Kee_eq_btosllball05_DPC
    kind  : E.g. bkg, sig
    cfg   : Configuration of the training
    '''
```

- Try to align When using ternary expressions like:

```python
samples     = None if self._cfg.dataset is None                        else self._cfg.dataset.samples
definitions = None if samples           is None or kind not in samples else samples[kind].definitions
```

- The code should be aligned for equal signs:

```python
def test_hash_simple():
    '''
    Function testing the hashing of a s list of python objects
    '''
    obj = [1, 'name', [1, 'sub', 'list'], {'x' : 1}]
    val = hashing.hash_object(obj)
```

- In imports:

```python
from omegaconf   import OmegaConf
from dmu.generic import hashing
from dmu         import LogStore

log=LogStore.add_logger('dmu:test_hashing')
```

align the `import` keyword.

- In dictionaries using colons:

```python
    data = {
        'Name': ['Alice', 'Bob', 'Charlie'],
        'Age' : [25, 30, 35],
        'City': ['New York', 'London', 'Paris']
        }
```

Use at least one space between the code and the return statement as in:

```python
        '''
        data = load_data(package = package, fpath = loc)

        return cls(**data)
```

- Remove unnecessary spaces and align code for readability, e.g. make:

```python
from pathlib     import Path
from typing      import Final

from rx_common   import Qsq, Project, Trigger
from fitter      import Systematic
from fitter      import ToyPlotter, ToyPlotterConf
from fitter      import YieldGrid
from dmu         import LogStore
from dmu.plotting import SavingConf

```

into:

```python
from pathlib      import Path
from typing       import Final
from rx_common    import Qsq, Project, Trigger
from fitter       import Systematic
from fitter       import ToyPlotter, ToyPlotterConf
from fitter       import YieldGrid
from dmu          import LogStore
from dmu.plotting import SavingConf
```

# Imports

- DO NOT use imports inside functions. All the imports must be at the beggining of the module
- When importing make sure that the `import` statements come first, then the
`from` ones, as in:

```python
import math
import pytest

from dmu         import LogStore
from dmu.generic import caching
```

in docstrings that list parameters as in:

```python
        '''
        Parameters
        -------------
        brem    : Brem category to fit 
        signal  : Signal component, needed to get constraints for CR fit
        cfg_fit : Full fit configuration
        '''
 
```

# Docstrings

Docstrings should always be added at the beggining of modules and should describe
briefly what the module contains as in:

```python
'''
This file is meant to hold tests for the caching
utilities in generic/caching.py
'''
import math
import pytest
```

Functions should also have docstrings and they should look like:

```python
    def __pick_parameter(self, name : str) -> bool:
        '''
        Parameters
        -------------
        name: Parameter name from SS fit

        Returns
        -------------
        True if this parameter is meant to be constrained
        '''
        par_names = self._cfg_cmb.constraints.parameters[self._q2bin]

```

Pydantic attributes should be documented with a docstring.
The class itself should be documented with another docstring, e.g:

```python
class User(BaseModel):
    '''
    This class is used to describe a user
    '''

    name: str
    '''The user's full name.'''

    age: int
    '''The user's age in years.'''
```

- Use docstring also for constants. They should explain why you need them and what they are, e.g.:

```python
_MAX_CPU : Final[int] = 4
'''Maximum allowed number of CPUS'''
```

do not use comments AND docstrings to document constants. Use only docstrings.

# Separation between methods, functions, etc

Separate functions and methods with a hash and dashes as in:

```python
# ----------------------
@pytest.fixture(scope='session', autouse=True)
def initialize():
    '''
    This will run before any test
    '''
    LogStore.set_level('dmu:fsystem:fcopy', 10)
# ----------------------
def _make_paths(
    dir_path  : Path, 
    make_file : bool,
```

# Special files

## __init__.py

In this file use:

Lists: for `__ALL__` e.g.:

```python
__ALL__ = [
    'Reader', 
    'Writter', 
    'Checker']
```
