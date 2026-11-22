'''
Module holding configuration classes for plots
'''

import matplotlib.colors as mcolors

from pathlib     import Path
from typing      import Final, Literal
from pydantic    import BaseModel, model_validator
from dmu.generic import Serializable

LineStyles = Literal['-', '--', ':', '.-', '']
HistTypes  = Literal['step', 'fill', 'bar', 'barstep', 'band']
YScale     = Literal['linear', 'log']

_QNT_MIN : Final[float] = 0.5
'''Smallest allowed quantile when calculating bounds from the data'''

LegendValue = float | str | bool | list[float]
'''Allowed types for values of matplotlib legend keyword arguments'''
# --------------------------------------
class HistConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class meant to hold configuration to
    style plots of histograms
    '''
    linestyle : LineStyles | None = None
    '''Line style, if not set the plotter default is used'''

    histtype : HistTypes | None = None
    '''Histogram type, if not set the plotter default is used'''

    color : str | None = None
    '''Color, if not set the plotter default is used'''

    alpha : float | None = None
    '''Transparency, if not set the plotter default is used'''
    # ---------------------------------
    def kwargs(self) -> dict[str, str | float]:
        '''
        Returns
        -------------
        Dictionary with the set styling options, meant to be passed
        as keyword arguments to the histogram plotting method
        '''
        d_kw : dict[str, str | float] = {}

        if self.linestyle is not None:
            d_kw['linestyle'] = self.linestyle
        if self.histtype is not None:
            d_kw['histtype'] = self.histtype
        if self.color is not None:
            d_kw['color'] = self.color
        if self.alpha is not None:
            d_kw['alpha'] = self.alpha

        return d_kw
# --------------------------------------
class SavingConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration needed to save plots
    '''
    plt_dir : Path
# --------------------------------------
class LineConf(BaseModel, frozen=True, strict=True, extra='forbid'):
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
class VLineConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class configuring vertical lines in plots, with keyword
    arguments mirroring those of matplotlib axvline
    '''
    x     : float
    label : str | None = None
    ls    : LineStyles | None = None
    c     : str | None = None
    lw    : float | None = None
    # ---------------------------------
    @model_validator(mode = 'after')
    def _validate(self) -> 'VLineConf':
        if self.c is not None and self.c not in mcolors.cnames:
            raise ValueError(f'Invalid color: {self.c}')

        return self
    # ---------------------------------
    def kwargs(self) -> dict[str, str | float]:
        '''
        Returns
        -------------
        Dictionary with the set options, meant to be passed
        as keyword arguments to matplotlib axvline
        '''
        d_kw : dict[str, str | float] = {'x' : self.x}

        if self.label is not None:
            d_kw['label'] = self.label
        if self.ls is not None:
            d_kw['ls'] = self.ls
        if self.c is not None:
            d_kw['c'] = self.c
        if self.lw is not None:
            d_kw['lw'] = self.lw

        return d_kw
# --------------------------------------
class GenericConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class storing generic settings
    '''
    size : tuple[int,int]
# --------------------------------------
class BinningConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class describing the binning of an axis.

    Either explicit bounds or a quantile, from which the bounds are
    calculated from the data, must be provided, but not both
    '''
    low    : float | None = None
    '''Lower edge of the first bin'''

    high   : float | None = None
    '''Upper edge of the last bin'''

    n_bins : int
    '''Number of bins'''

    quantile : float | None = None
    '''Quantile in (0.5, 1.0] used to calculate the bounds from the data'''
    # --------------------------------------
    @model_validator(mode='after')
    def _validate(self) -> 'BinningConf':
        if self.quantile is None:
            if self.low is None or self.high is None:
                raise ValueError('Either low/high or quantile must be provided')

            if self.low >= self.high:
                raise ValueError(f'low ({self.low}) must be less than high ({self.high})')
        else:
            if self.low is not None or self.high is not None:
                raise ValueError('quantile and low/high are mutually exclusive')

            if not _QNT_MIN < self.quantile <= 1.0:
                raise ValueError(f'Invalid quantile: {self.quantile}, value needs to be in (0.5, 1.0] interval')

        if self.n_bins < 1:
            raise ValueError(f'n_bins must be >= 1, got {self.n_bins}')

        return self
# --------------------------------------
class PlotConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class specifying how to plot a variable
    '''
    binning    : BinningConf
    '''Axis binning'''

    yscale     : YScale = 'linear'
    '''Scale of the Y axis'''

    labels     : tuple[str,str] | None = None
    '''X and Y axis labels, falling back to variable name and "Entries"'''

    name       : str | None = None
    '''Name of the output file, falling back to the variable name'''

    normalized : bool = False
    '''Whether the histogram should be normalized to unit area'''

    styling    : dict[str,HistConf] = {}
    '''Mapping from sample label to histogram styling'''

    vline      : VLineConf | None = None
    '''Vertical line to overlay on the plot'''

    title      : str | None = None
    '''Title of the plot'''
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
class StatsConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of statistics
    to be printed in the sample labels
    '''
    sumw : str | None = None
    '''Format string for the sum of weights, added to the sample labels'''
# --------------------------------------
class FWHMConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of the FWHM plugin for one variable
    '''
    plot    : bool
    '''Whether the KDE should be drawn'''

    obs     : tuple[float, float]
    '''Range of the observable where the KDE is computed'''

    add_std : bool = False
    '''Whether the standard deviation should be added to the title'''

    format  : str
    '''Format string used to print the FWHM in the title'''
# --------------------------------------
class StatsPluginConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of the stats plugin for one variable
    '''
    mean : str | None = None
    '''Format string for the weighted mean'''

    rms  : str | None = None
    '''Format string for the weighted RMS'''

    sum_wgt : str | None = None
    '''Format string for the sum of weights'''
# --------------------------------------
class PullsConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of the pulls plugin for one variable
    '''
    pass
# --------------------------------------
class ErrorsConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of the errors plugin for one variable
    '''
    format : str
    '''Format string used to print the median error'''

    symbol : str = r'\varepsilon'
    '''LaTeX symbol representing the error'''

    color  : str = 'red'
    '''Color of the vertical line'''
    # ---------------------------------
    @model_validator(mode = 'after')
    def _validate(self) -> 'ErrorsConf':
        if self.color not in mcolors.cnames:
            raise ValueError(f'Invalid color: {self.color}')

        return self
# --------------------------------------
class PluginConf(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of plugins,
    mapping variable names to their plugin settings
    '''
    fwhm   : dict[str,FWHMConf] | None = None
    '''Mapping from variable name to FWHM plugin settings'''

    stats  : dict[str,StatsPluginConf] | None = None
    '''Mapping from variable name to stats plugin settings'''

    pulls  : dict[str,PullsConf] | None = None
    '''Mapping from variable name to pulls plugin settings'''

    errors : dict[str,ErrorsConf] | None = None
    '''Mapping from variable name to errors plugin settings'''
# --------------------------------------
class Config1D(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class meant to hold configuration used to make 1D plots
    '''
    saving : SavingConf
    '''Configuration for where and how plots are saved'''

    plots  : dict[str,PlotConf]
    '''Mapping from variable name to its plot configuration'''

    general     : GenericConf | None = None
    '''General canvas configuration'''

    definitions : dict[str,str] | None = None
    '''Mapping from new column name to the expression defining it'''

    selection   : dict[str,str] | None = None
    '''Mapping from cut name to the expression used to filter the dataframe'''

    legend      : dict[str,LegendValue] | None = None
    '''Keyword arguments passed to matplotlib legend'''

    plugin      : PluginConf | None = None
    '''Configuration of plugins'''

    stats       : StatsConf | None = None
    '''Configuration of statistics added to the sample labels'''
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
class Dataset(BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class representing a source of data
    '''
    friends : dict[str,str]
# --------------------------------------
class OverlayConf(BaseModel, frozen=True, strict=True, extra='forbid'):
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
class DsetOverlayConf(OverlayConf, frozen=True, strict=True, extra='forbid'):
    '''
    Class controlling configuration of
    DsetOverlay
    '''
    datasets : dict[str,Dataset]
# --------------------------------------
