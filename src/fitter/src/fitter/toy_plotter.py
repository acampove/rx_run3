'''
Module holding ToyPlotter class
'''
import os
import re
import numpy
import pandas            as pnd
import seaborn           as sns
import matplotlib.pyplot as plt

from dmu          import LogStore
from typing       import Final
from pathlib      import Path
from scipy.stats  import norm
from ROOT         import RDF
from pydantic     import BaseModel, RootModel, model_validator
from dmu.generic  import Serializable
from dmu.plotting import Config1D, GenericConf, MissingVariable, PlotConf, Plotter1D, SavingConf
from dmu.plotting import LineStyles, PluginConf, VLineConf
from dmu.stats    import ToyStatistic
from functools    import cached_property
from rx_common    import Project

log=LogStore.add_logger('fitter:toy_plotter')
_TOY_INDEX        : Final[str] = 'Toy'
'''Name of column identifying different fits'''
_RGXPAR           : Final[str] = r'(?P<name>.+)_(?:val|err|pul|unc|gen)'
'''Regex extracting parameter name from columns created by ToyPlotter._reformat_df'''
_SFX_VAL          : Final[str] = '_val'
'''Suffix of columns holding values of fitted parameters'''
_SFX_PUL          : Final[str] = '_pul'
'''Suffix of columns holding pull distributions of fitted parameters'''
_PULL_PLACEHOLDER : Final[str] = 'VAR'
'''Placeholder in the x axis label of pull plots, replaced by the parameter latex name'''
_DFT_GEN_FMT      : Final[str] = '.2f'
'''Default format of the generated value shown in the label of the vline'''
_FNAME_CORR       : Final[str] = 'correlations.png'
'''Name of the file with the correlation matrix plot'''

# ----------------------
class ParameterInfo(RootModel[dict[ToyStatistic,float]], frozen = True, strict = True):
    '''
    Class representing parameter information, each entry represents a statistic associated to parameter
    (e.g. mean) to its value
    '''
    # ------------------------------
    @cached_property
    def bias(self) -> float:
        '''
        Difference in percent between generated value and median across toys
        '''
        med = self.root[ToyStatistic.median   ]
        gen = self.root[ToyStatistic.generated]

        return 100 * (med - gen) / gen
    # ------------------------------
    def __str__(self) -> str:
        '''
        Returns
        -------------
        One line per statistic, with statistic names aligned in columns
        '''
        width = max(len(stat) for stat in self.root)
        return '\n'.join(f'{stat.ljust(width)} : {value:.4e}' for stat, value in self.root.items())
# ----------------------
class ToySummary(RootModel[dict[str,ParameterInfo]], Serializable, frozen = True, strict = True):
    '''
    Class meant to store summary of toy fits
    '''
    # ----------------------
    @cached_property
    def project(self) -> Project:
        '''
        Project associated to current toy summary
        '''
        for proj in Project:
            if f'{proj}_val' not in self.root:
                continue

            return proj

        raise ValueError(f'Project not found for current fit summary:\n {self}')
    # ----------------------
    def __str__(self) -> str:
        '''
        Returns
        -------------
        Readable, indented text with one block per parameter and
        one line per statistic
        '''
        lines : list[str] = []
        for par_name, info in self.root.items():
            lines.append(f'{par_name}:')
            lines.extend(f'  {line}' for line in str(info).splitlines())

        return '\n'.join(lines)
# ----------------------
class CorrelationConf(BaseModel, frozen = True, strict = True, extra = 'forbid'):
    '''
    Class holding configuration of the correlation matrix plot
    '''
    size      : tuple[int,int]
    '''Size of the figure'''

    title     : str
    '''Title of the plot'''

    xrotation : int
    '''Rotation angle of the x axis labels'''

    annot     : bool | None = None
    '''Whether to annotate the heatmap with the correlation values'''

    fmt       : str | None = None
    '''Format of the annotated correlation values'''

    vmin      : float | None = None
    '''Minimal value of the color scale'''

    vmax      : float | None = None
    '''Maximal value of the color scale'''

    cmap      : str | None = None
    '''Name of the color map'''

    linewidth : float | None = None
    '''Width of the lines separating cells'''

    annot_kws : dict[str,int] | None = None
    '''Keyword arguments for the annotations'''
    # ------------------------------
    def kwargs(self) -> dict[str, str | float | bool | dict[str,int]]:
        '''
        Returns
        -------------
        Dictionary with the set options, meant to be passed
        as keyword arguments to the seaborn heatmap
        '''
        d_kw : dict[str, str | float | bool | dict[str,int]] = {}

        if self.annot is not None:
            d_kw['annot'] = self.annot
        if self.fmt is not None:
            d_kw['fmt'] = self.fmt
        if self.vmin is not None:
            d_kw['vmin'] = self.vmin
        if self.vmax is not None:
            d_kw['vmax'] = self.vmax
        if self.cmap is not None:
            d_kw['cmap'] = self.cmap
        if self.linewidth is not None:
            d_kw['linewidth'] = self.linewidth
        if self.annot_kws is not None:
            d_kw['annot_kws'] = self.annot_kws

        return d_kw
# ----------------------
class GeneratedConf(BaseModel, frozen = True, strict = True, extra = 'forbid'):
    '''
    Class holding configuration of the line indicating
    the generated value of a parameter
    '''
    label : str
    '''Label of the line, the generated value is appended to it'''

    ls    : LineStyles | None = None
    '''Line style'''

    c     : str | None = None
    '''Line color'''

    lw    : float | None = None
    '''Line width'''

    fmt   : str | None = None
    '''Format of the generated value shown in the label'''
# ----------------------
class SummaryConf(BaseModel, frozen = True, strict = True, extra = 'forbid'):
    '''
    Class holding configuration of the summary of toy fits
    '''
    parameters : list[str]
    '''List of parameters to include in the summary'''

    quantities : list[ToyStatistic]
    '''List of statistics to calculate for each parameter'''
# ----------------------
class ToyPlotterConf(Serializable, BaseModel, frozen = True, strict = True, extra = 'forbid'):
    '''
    Class meant to hold configuration used by ToyPlotter
    '''
    saving      : SavingConf
    '''Configuration for where and how plots are saved'''

    plots       : dict[str,PlotConf]
    '''Mapping from variable name to its plot configuration'''

    general     : GenericConf | None = None
    '''General canvas configuration'''

    plugin      : PluginConf | None = None
    '''Configuration of plugins'''

    correlation : CorrelationConf
    '''Configuration of the correlation matrix plot'''

    generated   : GeneratedConf
    '''Configuration of the line indicating generated values'''

    pulls       : PlotConf
    '''Template configuration of the pull plots'''

    summary     : SummaryConf
    '''Configuration of the toy fit summary'''
    # ------------------------------
    @model_validator(mode = 'after')
    def _validate(self) -> 'ToyPlotterConf':
        if self.pulls.labels is None:
            raise ValueError('Pull plot configuration must define axis labels')

        return self
# ----------------------
class ToyPlotter:
    '''
    Class in charge of:

    - Picking up pandas dataframe with fit results
    - Plotting
        - Pulls
        - Distributions of variables
        - Errors of fitted variables
        - Correlation matrix
    '''
    # ----------------------
    def __init__(self, df : pnd.DataFrame, cfg : ToyPlotterConf):
        '''
        Parameters
        -------------
        cfg    : Configuration specifying how to plot
        df     : Pandas dataframe with information from toy fits
        Columns:

        Parameter, Value, Error, Gen, Toy, GOF, Valid
        '''
        self._validate_input(df = df)

        # WARNING: Update this when a new toy-wise quantity added
        # These columns have the same values for all the fitting parameters
        # belonging to a given fit
        self._toywise_columns = ['GOF', 'Valid', 'Hash']

        self._l_par = df['Parameter'].unique().tolist()
        self._df    = self._preprocess_df(df=df)
        self._d_tex = self._get_latex_names(cfg=cfg)
        self._d_gen = self._get_gen_values(df=df)

        cfg      = self._add_pull_config(cfg=cfg)
        cfg      = self._add_gen_config(cfg=cfg)
        self._cfg = cfg

        self._ana_dir = Path(os.environ['ANADIR'])
        cfg_1d        = Config1D(
            saving  = SavingConf(plt_dir = self._ana_dir / cfg.saving.plt_dir),
            plots   = cfg.plots,
            general = cfg.general,
            plugin  = cfg.plugin)
        self._cfg_1d  = cfg_1d
    # ----------------------
    def _validate_input(self, df : pnd.DataFrame) -> None:
        '''
        Parameters
        -------------
        df : DataFrame with fitting parameters
        '''
        if len(df) == 0:
            raise ValueError('Empty dataframe')

        for _, df_par in df.groupby('Parameter'):
            if df_par['Toy'].duplicated().any():
                raise ValueError('DataFrame has duplicated values in Toy column')
    # ----------------------
    def _get_latex_names(
        self,
        cfg: ToyPlotterConf) -> dict[str,str]:
        '''
        Parameters
        -------------
        cfg: Configuration

        Returns
        -------------
        Dictionary mapping parameter names with their latex version
        '''
        d_latex    = {}
        for par_name in self._l_par:
            name = f'{par_name}{_SFX_VAL}'
            if name not in cfg.plots:
                log.debug(f'Failed to find configuration for {par_name}')
                continue

            labels = cfg.plots[name].labels
            if labels is None:
                log.debug(f'Failed to find labels for {par_name}')
                continue

            latex_name = labels[0]

            d_latex[par_name] = latex_name

        return d_latex
    # ----------------------
    def _get_gen_values(self, df : pnd.DataFrame) -> dict[str,float]:
        '''
        Parameters
        -------------
        df: DataFrame with parameter information

        Returns
        -------------
        Dictionary mapping parameter name to generated value (used to make toys)
        '''
        fail = False
        d_gen= {}

        for key, df_par in df.groupby('Parameter'):
            par_name = str(key)
            gen_vals = df_par['Gen'].unique().tolist()
            ngen     = len(gen_vals)

            if ngen != 1:
                fail = True
                for val in gen_vals:
                    log.info(f'{val:.4e}')
                log.error(f'Found {ngen} Gen values for: {par_name}')
                log.info(df_par['Gen'].value_counts())
                log.info(20 * '-')
                continue

            gen_val : float = gen_vals[0]
            d_gen[par_name] = gen_val

        if fail:
            raise ValueError('Multiple generating values')

        return d_gen
    # ----------------------
    def _add_gen_config(self, cfg : ToyPlotterConf) -> ToyPlotterConf:
        '''
        Parameters
        -------------
        cfg : Config passed to initializer

        Returns
        -------------
        Config with `vline` sections added to `_val` plots
        and with the generation value
        '''
        cfg_gen = cfg.generated
        fmt     = cfg_gen.fmt if cfg_gen.fmt is not None else _DFT_GEN_FMT

        d_plots = dict(cfg.plots)
        for par_name in self._d_tex:
            name  = f'{par_name}{_SFX_VAL}'
            vline = VLineConf(
                x     = self._d_gen[par_name],
                label = f'{cfg_gen.label}={format(self._d_gen[par_name], fmt)}',
                ls    = cfg_gen.ls,
                c     = cfg_gen.c,
                lw    = cfg_gen.lw)

            plot = d_plots[name].model_copy(update = {'vline' : vline})
            d_plots[name] = plot

        return cfg.model_copy(update = {'plots' : d_plots})
    # ----------------------
    def _add_pull_config(self, cfg : ToyPlotterConf) -> ToyPlotterConf:
        '''
        Parameters
        -------------
        cfg : Plotting configuration

        Returns
        -------------
        Same configuration as input with the configuration for the pull plots
        added to the `plots` field.
        '''
        cfg_pul = cfg.pulls
        if cfg_pul.labels is None:
            raise ValueError('Pull plot configuration must define axis labels')

        d_plots = dict(cfg.plots)
        for par_name, latex_name in self._d_tex.items():
            labels = (cfg_pul.labels[0].replace(_PULL_PLACEHOLDER, latex_name), cfg_pul.labels[1])
            plot   = cfg_pul.model_copy(update = {'labels' : labels})

            d_plots[f'{par_name}{_SFX_PUL}'] = plot

        return cfg.model_copy(update = {'plots' : d_plots})
    # ----------------------
    def _preprocess_df(self, df : pnd.DataFrame) -> pnd.DataFrame:
        '''
        Parameters
        -------------
        df: Pandas dataframe with rows as parameters and columns as fit information

        Returns
        -------------
        Dataframe with columns corresponding to parameters, e.g:

        a_val  a_err  a_gen  ...

        each row corresponds to a fit
        '''
        df   = df.sort_values(by = 'Parameter').reset_index(drop = True)
        l_df = []
        for key, df_par in df.groupby('Parameter'):
            name   = str(key)
            df_ref = self._reformat_df(df=df_par, name=name)
            df_ref = df_ref.set_index(_TOY_INDEX, drop=True)
            l_df.append(df_ref)

        # Extract toy-wise columns from any of the dataframes
        d_toy_col : dict[str,pnd.Series] = {}
        for column in self._toywise_columns:
            df                = l_df[-1]
            d_toy_col[column] = df[column]

        # Remove toy-wise columns from all dataframes
        l_df_strip : list[pnd.DataFrame] = [
            df.drop(columns=self._toywise_columns) for df in l_df ]

        # Concatenate horizontally
        df = pnd.concat(
            objs         = l_df_strip,
            axis         = 1,
            ignore_index = False)

        # Add back toy wise columns, once
        for name, series in d_toy_col.items():
            df[name] = series

        return df
    # ----------------------
    def _get_rdf(self) -> RDF.RNode:
        '''
        Returns
        -------------
        ROOT dataframe meant to be passed to Plotter1d
        '''
        data : dict[str,numpy.ndarray] = {}
        for name in self._df.columns:
            values = self._df[name]
            try:
                array  : numpy.ndarray = numpy.asarray(values, dtype=float)
            except Exception as exc:
                raise ValueError(f'Cannot convert column \"{name}\" into array of floats') from exc

            log.debug(f'Column {name}, shape {array.shape}')
            data[name] = array

        rdf = RDF.FromNumpy(data)

        return rdf
    # ----------------------
    def _reformat_df(
        self,
        df   : pnd.DataFrame,
        name : str) -> pnd.DataFrame:
        '''
        Parameters
        -------------
        df  : Pandas dataframe with quanities (Value, Error, ...) as columns and parameters in rows
        name: Name of parameter associated to this dataframe

        Returns
        -------------
        - Add pull and uncertainty columns
        - Rename columns using {name}_xxx
        '''
        df['Pull'] = (df['Value'] - df['Gen']) / df['Error']
        df['Unc' ] = 100 * df['Error'] / df['Value'].abs()

        d_name     = {
            'Gen'   : f'{name}_gen',
            'Pull'  : f'{name}_pul',
            'Unc'   : f'{name}_unc',
            'Value' : f'{name}_val',
            'Error' : f'{name}_err'}

        df = df.rename(columns=d_name)
        # No need of name, it is in the other columns already
        df = df.drop(columns='Parameter')

        return df
    # ----------------------
    def _print_params(self):
        '''
        Prints columns available in input dataframe
        '''
        l_parameter = sorted(self._l_par)

        log.info('Parameters found:')
        for name in l_parameter:
            log.info(name)
    # ----------------------
    def _plot_correlation_matrix(
        self,
        rdf      : RDF.RNode,
        plt_path : Path) -> None:
        '''
        - Formats the config for the correlation matrix plotting
        - Calculates correlation matrix from input data
        - Plots the correlations through MatrixPlotter

        Parameters
        -----------------
        rdf     : ROOT dataframe
        plt_path: Path to output plot
        '''
        cfg_cor = self._cfg.correlation

        d_tex = { f'{key}{_SFX_VAL}' : val for key, val in self._d_tex.items() }
        data  = rdf.AsNumpy(list(d_tex))
        df    = pnd.DataFrame(data)
        df    = df.rename(columns=d_tex)
        corr  = df.corr()
        mask  = numpy.triu(numpy.ones_like(corr, dtype=bool), k=1)

        plt.figure(figsize=cfg_cor.size)
        # The kwargs dictionary holds values of several different types, which
        # cannot be unpacked into the individually typed heatmap parameters
        # without a type error, hence the ignore
        sns.heatmap(corr, mask=mask, **cfg_cor.kwargs())  # pyrefly: ignore[bad-argument-type]
        plt.title(cfg_cor.title)
        plt.xticks(rotation=cfg_cor.xrotation)
        plt.savefig(plt_path)
        plt.close()
    # ----------------------
    def _value_from_quantity(self, quantity : ToyStatistic, parameter : str) -> float:
        '''
        Parameters
        -------------
        quantity : Statistic to calculate for the parameter
        parameter: Name of column in dataframe holding toy information

        Returns
        -------------
        Value of the statistic associated to the parameter
        '''
        series = self._df[parameter]

        match quantity:
            case ToyStatistic.mean:
                return float(series.mean())
            case ToyStatistic.median:
                return float(series.median())
            case ToyStatistic.pull:
                d_fit = self._get_pull_fit_pars(name=parameter)
                return d_fit['mu']
            case ToyStatistic.generated:
                match_par = re.fullmatch(_RGXPAR, parameter)
                if match_par is None:
                    raise ValueError(f'Failed to find generating value for column: {parameter}')

                par_name = match_par.group('name')
                if par_name not in self._d_gen:
                    raise ValueError(f'Failed to find generating value for parameter: {par_name}')

                return self._d_gen[par_name]
            case _:
                raise ValueError(f'Unsupported toy statistic: {quantity}')
    # ----------------------
    def _get_toys_summary(self) -> ToySummary:
        '''
        Returns
        -------------
        Dictionary with key-value pairs summarizing fits
        '''
        log.debug('Getting toys summary')

        pars = self._cfg.summary.parameters
        qtys = self._cfg.summary.quantities

        summary : dict[str,ParameterInfo] = dict()
        for par in pars:
            info         = { ToyStatistic(qty) : self._value_from_quantity(qty, par) for qty in qtys }
            summary[par] = ParameterInfo(root = info)

        toy_summary = ToySummary(root = summary)

        return toy_summary
    # ----------------------
    def _get_pull_fit_pars(self, name : str) -> dict[str,float]:
        '''
        Parameters
        -------------
        name: Name of column with pulls, e.g. a_pull

        Returns
        -------------
        Dictionary with keys as parameter names and values as fitted values
        '''
        log.debug(f'Getting pull parameters for {name}')

        df = self._df
        df = df[(df[name] > -4) & (df[name] < +4)]
        arr= df[name].to_numpy()

        mu, sg = norm.fit(arr)

        return {'mu' : float(mu), 'sg' : float(sg)}
    # ----------------------
    def plot(self) -> ToySummary:
        '''
        Returns
        -------------
        Object holding summary for parameter values in toys
        '''
        rdf = self._get_rdf()

        try:
            ptr = Plotter1D(d_rdf={'Toys' : rdf}, cfg=self._cfg_1d)
            ptr.run()
        except MissingVariable as exc:
            self._print_params()
            raise MissingVariable('Cannot plot variable, one of the variables was likely missing') from exc

        plt_path = self._cfg.saving.plt_dir / _FNAME_CORR
        plt_path.parent.mkdir(parents = True, exist_ok = True)

        self._plot_correlation_matrix(rdf=rdf, plt_path=plt_path)
        cfg_sum = self._get_toys_summary()

        return cfg_sum
# ----------------------
