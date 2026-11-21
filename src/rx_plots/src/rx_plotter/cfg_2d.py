'''
Module containing config model used to make 2D plots
'''
from pydantic     import BaseModel, field_validator
from dmu.generic  import Serializable
from rx_common    import Cuts

# ----------------------
class SavingConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class meant to hold saving-related configuration
    '''
    plt_dir : str
    '''Relative directory where plots will be saved, WRT $ANADIR'''
# ----------------------
class GeneralConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class meant to hold general canvas configuration
    '''
    size : list[int] = [15, 10]
    '''Canvas size, given as [width, height]'''
# ----------------------
class AxisConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class meant to describe one axis of a 2D plot
    '''
    binning : list[int|float]
    '''Axis binning, given as [low, high, n_bins]'''

    label : str
    '''Axis label, can contain latex'''
    # ------------------------
    @field_validator('binning')
    @classmethod
    def _validate_binning(cls, value : list[int|float]) -> list[int|float]:
        if len(value) != 3:
            raise ValueError(f'Invalid binning, expected [low, high, n_bins] but got: {value}')

        return value
# ----------------------
class SelectionConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class meant to hold selection needed on top of full selection

    Selection can be given either as a flat mapping of `Cuts` to expression,
    or nested under a `cuts` key. Both forms are normalized to a flat mapping
    '''
    cuts : dict[Cuts, str]
    '''Mapping of cut to expression to override'''
# ----------------------
class Config2D(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class meant to hold configuration used to make 2D plots
    '''
    saving   : SavingConf
    '''Configuration for where and how plots are saved'''

    general  : GeneralConf
    '''General canvas configuration'''

    selection: SelectionConf | None = None
    '''Selection to override, can be nested under `cuts` or given flat'''

    definitions: dict[str, str] = {}
    '''Custom columns to define in the RDF'''

    plots_2d : list[list[str|int|float|None]]
    '''
    List of 2D plot settings, each given as a list where:

    - [0] : x-axis name
    - [1] : y-axis name
    - [2] : z-axis name, can be `None`
    - [3] : name of the output file
    - [4] : whether the plot should use log scale or not
    '''

    axes     : dict[str, AxisConf]
    '''Mapping of axis name to its configuration'''
    # ------------------------
    @field_validator('selection', mode='before')
    @classmethod
    def _validate_selection(cls, value : 'dict|SelectionConf|None') -> 'dict|SelectionConf|None':
        if value is None or isinstance(value, SelectionConf):
            return value

        if isinstance(value, dict) and 'cuts' in value:
            return {'cuts' : value['cuts']}

        if isinstance(value, dict):
            return {'cuts' : value}

        return value
