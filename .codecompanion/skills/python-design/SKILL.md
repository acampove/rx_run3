---
name       : python-design 
description: Skill used to specify how python projects should be structured
---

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

