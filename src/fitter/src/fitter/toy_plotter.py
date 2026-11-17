# pyrefly: ignore-errors[unknown-variable-type, unknown-argument-type]
'''
Module holding ToyPlotter class
'''
import os
import re
import copy
import numpy
import pandas            as pnd
import seaborn           as sns
import matplotlib.pyplot as plt

from dmu          import LogStore
from typing       import Final
from pathlib      import Path
from scipy.stats  import norm
from ROOT         import RDF
from omegaconf    import DictConfig
from pydantic     import RootModel
from dmu.generic  import Serializable
from dmu.plotting import Plotter1D
from dmu.stats    import ToyStatistic
from functools    import cached_property
from rx_common    import Project

log=LogStore.add_logger('fitter:toy_plotter')
_TOY_INDEX : Final[str] = 'Toy' # Name of column identifying different fits
_RGXPAR    : Final[str] = r'(?P<name>.+)_(?:val|err|pul|unc|gen)'
'''Regex extracting parameter name from columns created by ToyPlotter._reformat_df'''

# TODO: Remove omegaconf and use pydantic for proper typing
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
class MissingVariableConfiguration(Exception):
    '''
    This exception will be risen if a variable is needed that
    does not have a configuration associated
    '''
    def __init__(self, message : str) -> None:
        super().__init__(message)
        self.message = message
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
    def __init__(self, df : pnd.DataFrame, cfg : DictConfig):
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

        cfg = self._add_pull_config(cfg=cfg)
        cfg = self._add_gen_config(cfg=cfg)

        self._ana_dir      = Path(os.environ['ANADIR'])
        cfg.saving.plt_dir = self._ana_dir / cfg.saving.plt_dir
        self._cfg   = cfg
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
        cfg: DictConfig) -> dict[str,str]:
        '''
        Parameters
        -------------
        cfg: Dictionary with configuration

        Returns
        -------------
        Dictionary mapping parameter names with their latex version
        '''
        d_latex    = {}
        for par_name in self._l_par:
            name = f'{par_name}_val'
            if name not in cfg.plots:
                log.debug(f'Failed to find configuration for {par_name}')
                continue

            latex_name = cfg.plots[name].labels[0]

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
    def _add_gen_config(self, cfg : DictConfig) -> DictConfig:
        '''
        Parameters
        -------------
        cfg : Config file pased to initializer

        Returns
        -------------
        Config file with `vline` sections added to `_val` plots
        and with the generation value
        '''
        cfg_gen = cfg.generated
        fmt     = '.2f'

        if 'fmt' in cfg_gen:
            fmt = cfg_gen['fmt']
            del cfg_gen['fmt'] # This will be passed to axvline, which does not take fmt

        for par_name in self._d_tex:
            cfg_gen_par          = copy.deepcopy(cfg_gen)
            cfg_gen_par.x        = self._d_gen[par_name]
            value                = format(cfg_gen_par.x, fmt)
            cfg_gen_par['label'] = f'{cfg_gen_par.label}={value}'

            cfg.plots[f'{par_name}_val']['vline'] = cfg_gen_par

        return cfg
    # ----------------------
    def _add_pull_config(self, cfg : DictConfig) -> DictConfig:
        '''
        Parameters
        -------------
        cfg : Plotting configuration dictionary

        Returns
        -------------
        Same dictionary as input with the configuration for the pull plots
        added to the `plots` field.
        '''
        for par_name, latex_name in self._d_tex.items():
            cfg_pul = cfg.pulls
            xlabel  = cfg_pul.labels[0]
            xlabel  = xlabel.replace('VAR', latex_name)

            cfg_pul = copy.deepcopy(cfg_pul)
            cfg_pul.labels[0] = xlabel

            cfg.plots[f'{par_name}_pul'] = cfg_pul

        return cfg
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
        cfg_cor = copy.deepcopy(cfg_cor)
        xrot    = cfg_cor.rotation.x
        size    = cfg_cor.size
        title   = cfg_cor.title
        del cfg_cor['size']
        del cfg_cor['title']
        del cfg_cor['rotation']

        d_tex = { f'{key}_val' : val for key, val in self._d_tex.items() }
        data  = rdf.AsNumpy(list(d_tex))
        df    = pnd.DataFrame(data)
        df    = df.rename(columns=d_tex)
        corr  = df.corr()
        mask  = numpy.triu(numpy.ones_like(corr, dtype=bool), k=1)

        plt.figure(figsize=size)
        sns.heatmap(corr, mask=mask, **cfg_cor)
        plt.title(title)
        plt.xticks(rotation=xrot)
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
            ptr = Plotter1D(d_rdf={'Toys' : rdf}, cfg=self._cfg)
            ptr.run()
        except ValueError as exc:
            self._print_params()
            raise MissingVariableConfiguration('Cannot plot variable, one of the variables was likely missing') from exc

        plt_path = Path(f'{self._cfg.saving.plt_dir}/correlations.png')
        plt_path.parent.mkdir(parents = True, exist_ok = True)

        self._plot_correlation_matrix(rdf=rdf, plt_path=plt_path)
        cfg_sum = self._get_toys_summary()

        return cfg_sum
# ----------------------
