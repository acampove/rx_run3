'''
Module holding configuration classes for plots
'''

import matplotlib.colors as mcolors

from pathlib   import Path
from typing    import Literal
from pydantic      import BaseModel, model_validator
from omegaconf   import OmegaConf, DictConfig
from dmu.generic import Serializable

LineStyles = Literal['-', '--', ':', '.-', '']
HistTypes  = Literal['step', 'fill', 'bar', 'barstep', 'band']
# --------------------------------------
class HistConf(BaseModel):
    '''
    Class meant to hold configuration to
    style plots of histograms
    '''
    linestyle: LineStyles
    histtype : HistTypes
# --------------------------------------
class SavingConf(BaseModel):
    '''
    Class holding configuration needed to save plots
    '''
    plt_dir : Path
# --------------------------------------
class LineConf(BaseModel):
    '''
    Class configuring lines in plots
    '''
    label     : str
    linestyle : LineStyles
    color     : str
    # ---------------------------------
    @model_validator(mode = 'after')
    def _validate(self) -> 'LineConf':
        if self.color not in mcolors.cnames:
            raise ValueError(f'Invalid color: {self.color}')

        return self
# --------------------------------------
class VLineConf(LineConf):
    '''
    Class configuring vertical lines in plots
    '''
    x : float
# --------------------------------------
class PlotConf(BaseModel):
    '''
    Class specifying how to plot a variable
    '''
    binning    : tuple[int,int,int]
    yscale     : Literal['linear', 'log']
    labels     : tuple[str,str]
    name       : str
    normalized : bool
    styling    : dict[str,HistConf]
    vline      : VLineConf
    # --------------------------------------
    def copy_cfg(self, suffix : str) -> 'PlotConf':
        '''
        Parameters
        ----------------
        suffix: Used for naming to distinguish this config

        Returns
        ----------------
        Copy of current object with prefix wherever it makes sense, e.g. name
        '''
        return self.model_copy(update = {'name' : f'{self.name}-{suffix}'})
# --------------------------------------
class GenericConf(BaseModel):
    '''
    Class storing generic settings
    '''
    size : tuple[int,int]
# --------------------------------------
class BinningConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class describing the binning of an axis
    '''
    low    : float
    '''Lower edge of the first bin'''

    high   : float
    '''Upper edge of the last bin'''

    n_bins : int
    '''Number of bins'''
    # --------------------------------------
    @model_validator(mode='after')
    def _validate(self) -> 'BinningConf':
        if self.low >= self.high:
            raise ValueError(f'low ({self.low}) must be less than high ({self.high})')

        if self.n_bins < 1:
            raise ValueError(f'n_bins must be >= 1, got {self.n_bins}')

        return self
# --------------------------------------
class Axis2DConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class meant to describe one axis of a 2D plot
    '''
    binning : BinningConf
    '''Axis binning configuration'''

    label : str
    '''Axis label, can contain latex'''
# --------------------------------------
class Plot2DConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class describing a single 2D plot
    '''
    varx : str
    '''Name of the variable to plot in the x-axis'''

    vary : str
    '''Name of the variable to plot in the y-axis'''

    wgt  : str|None = None
    '''Name of the column holding per-entry weights, can be `None`'''

    name : str
    '''Name of the output file'''

    log  : bool = False
    '''Whether the plot should use a log scale or not'''
# --------------------------------------
class Config2D(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class meant to hold configuration used to make 2D plots
    '''
    saving   : SavingConf
    '''Configuration for where and how plots are saved'''

    general  : GenericConf
    '''General canvas configuration'''

    plots_2d : list[Plot2DConf]
    '''List of 2D plot settings'''

    axes     : dict[str, Axis2DConf]
    '''Mapping of axis name to its configuration'''
# --------------------------------------
class Dataset(BaseModel):
    '''
    Class representing a source of data
    '''
    friends : dict[str,str]
# --------------------------------------
class OverlayConf(BaseModel):
    '''
    Class holding configuration for overlays
    of variables
    '''
    general  : GenericConf
    saving   : SavingConf
    plots    : dict[str,PlotConf]
    # --------------------------------------
    def copy_cfg(self, suffix : str) -> 'OverlayConf':
        '''
        Parameters
        ----------------
        suffix: Used for naming to distinguish this config

        Returns
        ----------------
        Copy of current object with prefix wherever it makes sense, e.g. paths
        '''
        new_plots = {key : val.copy_cfg(suffix = suffix) for key, val in self.plots.items() }

        return self.model_copy(update = {'plots' : new_plots})
    # --------------------------------------
    @property
    def as_dictconfig(self) -> DictConfig:
        data = self.model_dump()
        return OmegaConf.create(data)
# --------------------------------------
class DsetOverlayConf(OverlayConf):
    '''
    Class controlling configuration of
    DsetOverlay
    '''
    datasets : dict[str,Dataset]
# --------------------------------------
