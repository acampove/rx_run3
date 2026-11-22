'''
Module containing plotter class
'''
import json
import math

import numpy
import matplotlib.pyplot as plt

from pathlib           import Path
from typing            import Final
from hist              import Hist
from ROOT              import RDF
from scipy.stats       import norm
from matplotlib.figure import Figure
from dmu               import LogStore
from dmu.generic       import naming

from .config import Config1D, ErrorsConf, FWHMConf, LegendValue, StatsPluginConf
from .fwhm   import FWHM

log = LogStore.add_logger('dmu:plotting:Plotter1D')

WEIGHTS : Final[str] = 'weights'
'''Name of the column expected to hold the per-entry weights'''

_DEFAULT_HISTTYPE : Final[str] = 'errorbar'
'''Default matplotlib histogram type'''

_DEFAULT_LINESTYLE : Final[str] = 'none'
'''Default matplotlib line style'''

_YLIM_MARGIN : Final[float] = 1.2
'''Factor multiplying the largest bin content, used to set the upper Y limit'''

_PULL_LIM : Final[float] = 4.0
'''Pulls outside of the (-_PULL_LIM, _PULL_LIM) interval are excluded from the fit'''

_PULL_FIT_POINTS : Final[int] = 200
'''Number of points used to draw the Gaussian fit to the pulls'''

_PULL_TEXT_POS : Final[tuple[float,float]] = (0.0, 0.8)
'''Position, in axes coordinates, of the text with the pull fit results'''

_PULL_FONTSIZE : Final[int] = 30
'''Font size of the text with the pull fit results'''

_FIT_COLOR : Final[str] = 'black'
'''Color of the Gaussian fit curve drawn over the pulls'''

_PULL_LINE_COLOR : Final[str] = 'red'
'''Color of the vertical lines marking the pull fit results'''

CategoryData = dict[str, dict[str, numpy.ndarray]]
'''Mapping from variable name to a mapping from sample name to array of values'''
# --------------------------------------------
class MissingVariable(Exception):
    '''
    Meant to be risen when a variable requested in config is not
    found in dataframe
    '''
# --------------------------------------------
class Plotter1D:
    '''
    Class used to plot columns in ROOT dataframes
    '''
    # --------------------------------------------
    def __init__(self, d_rdf : dict[str, RDF.RNode], cfg : Config1D) -> None:
        '''
        Parameters:

        d_rdf (dict): Dictionary mapping the kind of sample with the ROOT dataframe
        cfg   (Config1D): Configuration, e.g. binning, ranges, etc
        '''
        if len(d_rdf) == 0:
            raise ValueError('Empty dataframe dictionary')

        self._cfg   = cfg
        self._d_rdf : dict[str, RDF.RNode]     = { name : self._preprocess_rdf(rdf=rdf, name=name) for name, rdf in d_rdf.items()}
        self._d_wgt : dict[str, numpy.ndarray] = self._get_weights()
        self._title : str = ''
        self._data  : CategoryData = self._get_data()
    # ----------------------
    def _preprocess_rdf(self, rdf : RDF.RNode, name : str) -> RDF.RNode:
        '''
        Parameters
        --------------
        rdf  : ROOT dataframe
        name : Name of sample associated to dataframe

        Returns
        --------------
        Preprocessed dataframe
        '''
        log.debug(f'Preprocessing dataframe for {name}')

        rdf = self._define_vars(rdf)
        if self._cfg.selection is not None:
            rdf = self._apply_selection(rdf)

        return rdf
    # ----------------------
    def _define_vars(self, rdf : RDF.RNode) -> RDF.RNode:
        '''
        Will define extra columns in dataframe and return updated dataframe
        '''
        if self._cfg.definitions is None:
            log.debug('No definitions section found, returning same RDF')
            return rdf

        log.info('Defining extra variables')
        for name, expr in self._cfg.definitions.items():
            log.debug(f'{name:<30}{expr:<150}')
            rdf = rdf.Define(name, expr)

        return rdf
    # ----------------------
    def _apply_selection(self, rdf : RDF.RNode) -> RDF.RNode:
        '''
        Will take dataframe, apply selection and return dataframe
        '''
        if self._cfg.selection is None:
            return rdf

        log.debug('Applying cuts')
        for name, cut in self._cfg.selection.items():
            log.debug(f'{name:<50}{cut:<150}')
            rdf = rdf.Filter(cut, name)

        return rdf
    # ----------------------
    def _get_weights(self) -> dict[str, numpy.ndarray]:
        '''
        Returns
        ----------------
        Dictionary mapping sample names to arrays of weights
        '''
        return {sam_name : self._read_weights(rdf=rdf) for sam_name, rdf in self._d_rdf.items()}
    # ----------------------
    def _read_weights(self, rdf : RDF.RNode) -> numpy.ndarray:
        '''
        Parameters
        -------------------
        rdf : ROOT dataframe with weights

        Returns
        -------------------
        Numpy array with weights or ones if no weight found
        '''
        v_col = rdf.GetColumnNames()
        l_col = [ col.c_str() for col in v_col ]

        if WEIGHTS not in l_col:
            nentries = rdf.Count().GetValue()
            log.debug(f'Weight "{WEIGHTS}" not found, using ones')

            return numpy.ones(nentries)

        log.debug(f'Weight {WEIGHTS} found')
        arr_wgt = rdf.AsNumpy([WEIGHTS])[WEIGHTS]

        return arr_wgt
    # ----------------------
    def _find_bounds(self, d_data : dict[str, numpy.ndarray], qnt : float) -> tuple[float, float]:
        '''
        Will take dictionary between kinds of data and numpy array
        Will return tuple with bounds, where the given quantile of the data is found
        '''
        l_max = []
        l_min = []

        for arr_val in d_data.values():
            minv = numpy.nanquantile(arr_val, 1 - qnt)
            maxv = numpy.nanquantile(arr_val,     qnt)

            l_max.append(maxv)
            l_min.append(minv)

        minx = min(l_min)
        maxx = max(l_max)

        if minx >= maxx:
            raise ValueError(f'Could not calculate bounds correctly: [{minx:.3e}, {maxx:.3e}]')

        return float(minx), float(maxx)
    # ----------------------
    def _get_data(self) -> CategoryData:
        '''
        Returns
        -------------
        Dictionary with:
        Key  : Category of data to plot
        Value: Dictionary with:
            Key  : Variable name
            Value: Numpy array with values of variable
        '''
        variables = list(self._cfg.plots)
        log.info(f'Will pick: {variables}')
        data : dict[str, dict[str, numpy.ndarray]] = {}

        log.info('Picking up data from dataframe:')
        for category, rdf in self._d_rdf.items():
            log.info(category)
            try:
                data[category] = rdf.AsNumpy(variables)
            except Exception as exc:
                columns = rdf.GetColumnNames()
                for column in columns:
                    log.error(column)

                raise MissingVariable(f'At least one variable missing from: {variables}') from exc

        # Swap keys, inner is variable, outer is category
        data_swap : CategoryData = {}
        for category, d_var in data.items():
            for variable, array in d_var.items():
                if variable not in data_swap:
                    data_swap[variable] = {}

                data_swap[variable][category] = array

        return data_swap
    #---------------------
    def _get_labels(self, var : str) -> tuple[str,str]:
        cfg_labels = self._cfg.plots[var].labels
        if cfg_labels is None:
            return var, 'Entries'

        return cfg_labels
    #---------------------
    def _get_binning(self, var : str, d_data : dict[str, numpy.ndarray]) -> tuple[float, float, int]:
        '''
        Returns the lower bound, upper bound and number of bins of the
        histogram of the given variable. Bounds are either taken from the
        configuration or calculated from the data using a quantile
        '''
        cfg_bin = self._cfg.plots[var].binning

        if cfg_bin.quantile is not None:
            log.info(f'Bounds not set for {var}, will calculated them')
            minx, maxx = self._find_bounds(d_data=d_data, qnt=cfg_bin.quantile)
            log.info(f'Using bounds [{minx:.3e}, {maxx:.3e}]')

            return minx, maxx, cfg_bin.n_bins

        low  = cfg_bin.low
        high = cfg_bin.high
        if low is None or high is None:
            raise ValueError(f'Bounds not set for variable {var}')

        log.debug(f'Using bounds [{low:.3e}, {high:.3e}]')

        return low, high, cfg_bin.n_bins
    # ----------------------
    def _get_fig_size(self) -> tuple[int,int] | None:
        '''
        Will read size list from config dictionary if found
        other wise will return None
        '''
        if self._cfg.general is None:
            return None

        return self._cfg.general.size
    #---------------------
    def _get_plot_name(self, var : str) -> str:
        name = self._cfg.plots[var].name
        if name is None:
            return var

        return name
    # --------------------------------------------
    def _save_plot(self, var : str, fig : Figure) -> Path:
        '''
        Parameters
        -----------------
        var (str)    : Name of variable, needed for plot name
        fig (Figure) : Figure where plot is been drawn

        Returns
        -----------------
        Path to plot
        '''
        d_leg : dict[str, LegendValue] = {} if self._cfg.legend is None else self._cfg.legend

        plt.legend(**d_leg)

        plt_dir = self._cfg.saving.plt_dir
        plt_dir.mkdir(parents=True, exist_ok=True)

        name = self._get_plot_name(var)

        plot_path = plt_dir / f'{name}.png'
        log.info(f'Saving to: {plot_path}')
        plt.tight_layout()
        plt.savefig(plot_path)
        plt.close(fig)

        return plot_path
    #-------------------------------------
    def _data_to_json(self, data : dict[str,float], name : str) -> None:
        # In case the values are numpy objects, which are not JSON
        # serializable
        data = { key : float(value)  for key, value in data.items() }

        plt_dir = self._cfg.saving.plt_dir
        plt_dir.mkdir(parents=True, exist_ok=True)

        name      = name.replace(' ', '_')
        json_path = plt_dir / f'{name}.json'
        with open(json_path, 'w', encoding='utf-8') as ofile:
            json.dump(data, ofile, indent=2, sort_keys=True)
    # ----------------------
    # TODO: Might need to move all plugins code elsewhere
    # and somehow register these plugins through config
    def _run_plugins(
            self,
            arr_val : numpy.ndarray,
            arr_wgt : numpy.ndarray,
            hst     : Hist,
            name    : str,
            varname : str,
            minx    : float,
            maxx    : float) -> None:
        '''
        arr_val: Array of values of variable to plot
        arr_wgt: Array of weights
        hst    : Histogram, needed to plot extra information
        name   : Name of variable
        minx   : Lower bound of the histogram
        maxx   : Upper bound of the histogram
        '''
        cfg_plg = self._cfg.plugin
        if cfg_plg is None:
            log.debug('No plugins found')
            return

        if cfg_plg.fwhm is not None and varname in cfg_plg.fwhm:
            log.debug(f'FWHM plugin found for variable {varname}')
            self._run_fwhm(
                arr_val = arr_val,
                arr_wgt = arr_wgt,
                hst     = hst,
                name    = name,
                varname = varname,
                cfg     = cfg_plg.fwhm[varname])

        if cfg_plg.stats is not None and varname in cfg_plg.stats:
            log.debug(f'stats plugin found for variable {varname}')
            self._run_stats(
                arr_val = arr_val,
                arr_wgt = arr_wgt,
                name    = name,
                varname = varname,
                cfg     = cfg_plg.stats[varname],
                minx    = minx,
                maxx    = maxx)

        if cfg_plg.pulls is not None and varname in cfg_plg.pulls:
            log.debug(f'pulls plugin found for variable {varname}')
            self._run_pulls(
                arr_val = arr_val,
                minx    = minx,
                maxx    = maxx)

        if cfg_plg.errors is not None and varname in cfg_plg.errors:
            log.debug(f'errors plugin found for variable {varname}')
            self._run_errors(
                arr_val = arr_val,
                cfg     = cfg_plg.errors[varname])
    # ----------------------
    def _run_errors(self, arr_val : numpy.ndarray, cfg : ErrorsConf) -> None:
        '''
        Parameters
        -------------
        arr_val: Numpy array storing errors
        cfg    : Configuration
        '''
        median = numpy.nanmedian(arr_val)
        median = float(median)
        val    = cfg.format.format(median)

        label = rf'$\mathrm{{Med}}({cfg.symbol})={val}$'

        plt.axvline(x=median, ls=':', label=label, c=cfg.color)
    # ----------------------
    def _run_pulls(self, arr_val : numpy.ndarray, minx : float, maxx : float) -> None:
        '''
        Parameters
        -------------------
        arr_val : Array of X axis values to plot
        minx    : Lower bound of the histogram
        maxx    : Upper bound of the histogram
        '''
        size   = len(arr_val)
        mask   = (arr_val > -_PULL_LIM) & (arr_val < _PULL_LIM)

        mu, sg = norm.fit(arr_val[mask])
        em     = sg / math.sqrt(2 * (size - 1))
        es     = sg / math.sqrt(size)

        arr_x  = numpy.linspace(minx, maxx, _PULL_FIT_POINTS)
        arr_y  = norm.pdf(arr_x, mu, sg)
        bw     = (maxx - minx) / _PULL_FIT_POINTS
        area   = bw * arr_y.sum()
        arr_y  = arr_y / area

        plt.plot(arr_x, arr_y, label='Fit', color=_FIT_COLOR)

        stats = rf'''
        $\mu={mu:.3f}\pm {em:.3f}$
        $\sigma={sg:.3f}\pm {es:.3f}$
        '''
        ax= plt.gca()
        ax.text(x=_PULL_TEXT_POS[0], y=_PULL_TEXT_POS[1], s=stats, fontsize=_PULL_FONTSIZE, transform=ax.transAxes)

        ax.axvline(x=mu     , ls=':', lw=1, c=_PULL_LINE_COLOR)
        ax.axvline(x=mu - sg, ls='-', lw=1, c=_PULL_LINE_COLOR)
        ax.axvline(x=mu + sg, ls='-', lw=1, c=_PULL_LINE_COLOR)
    # ----------------------
    def _trim_to_range(
        self,
        minx : float,
        maxx : float,
        val  : numpy.ndarray,
        wgt  : numpy.ndarray) -> tuple[numpy.ndarray, numpy.ndarray]:
        '''
        Parameters
        -------------
        minx: Lower bound of the histogram
        maxx: Upper bound of the histogram
        val : Array of values in the 'x' axis
        wgt : Array of weights

        Returns
        -------------
        Tuple with the values and weights, but in the plotting range only
        '''
        flags = (minx < val) & (val < maxx)
        val   = val[flags]
        wgt   = wgt[flags]

        return val, wgt
    #-------------------------------------
    def _run_stats(
            self,
            arr_val : numpy.ndarray,
            arr_wgt : numpy.ndarray,
            varname : str,
            name    : str,
            cfg     : StatsPluginConf,
            minx    : float,
            maxx    : float) -> None:
        '''
        Parameters
        -------------------
        arr_val : Array of X axis values to plot
        arr_wgt : Array of weights
        varname : Variable name
        name    : Name of the label, when plotting multiple distributions
        cfg     : Configuration for the statistics plugin
        minx    : Lower bound of the histogram
        maxx    : Upper bound of the histogram
        '''
        arr_val, arr_wgt = self._trim_to_range(minx=minx, maxx=maxx, val=arr_val, wgt=arr_wgt)

        this_title = ''
        data       : dict[str,float] = {}
        if cfg.sum_wgt is not None:
            sumv = numpy.sum(arr_wgt)
            this_title += cfg.sum_wgt.format(sumv) + '; '
            data['sum'] = sumv

        if cfg.mean is not None:
            mean = numpy.average(arr_val, weights=arr_wgt)
            this_title += cfg.mean.format(mean) + '; '
            data['mean'] = mean

        if cfg.rms  is not None:
            mean        = numpy.average(arr_val, weights=arr_wgt)
            arr_delta   : numpy.ndarray = (arr_val - mean) ** 2
            rms         = numpy.sqrt(numpy.average(arr_delta, weights=arr_wgt))
            this_title += cfg.rms.format(rms ) + '; '
            data['rms'] = rms

        label = naming.clean_special_characters(name=name)
        self._data_to_json(data = data, name = f'stats_{varname}_{label}')

        self._title+= f'\n{name}: {this_title}'
    #-------------------------------------
    def _run_fwhm(
            self,
            arr_val : numpy.ndarray,
            arr_wgt : numpy.ndarray,
            hst     : Hist,
            varname : str,
            name    : str,
            cfg     : FWHMConf) -> None:

        arr_bin_cnt = hst.values()
        maxy        = float(numpy.max(arr_bin_cnt))
        obj         = FWHM(cfg=cfg.model_dump(), val=arr_val, wgt=arr_wgt, maxy=maxy)
        fwhm = obj.run()

        form        = cfg.format
        this_title  = form.format(fwhm)
        data        : dict[str,float] = {}

        if cfg.add_std:
            mu         = numpy.average(arr_val, weights=arr_wgt)
            arr_delta  : numpy.ndarray = (arr_val - mu) ** 2
            var        = float(numpy.average(arr_delta, weights=arr_wgt))
            std        = math.sqrt(var)
            form       = form.replace('FWHM', 'STD')
            this_title+= '; ' + form.format(std)
            data       = {'mu' : mu, 'std' : std, 'fwhm' : fwhm}

        self._data_to_json(data = data, name = f'fwhm_{varname}_{name}')

        self._title+= f'\n{name}: {this_title}'
    #-------------------------------------
    def _plot_var(self, var : str) -> float:
        '''
        Will plot a variable from a dictionary of dataframes

        Parameters
        --------------------
        var: name of column

        Return
        --------------------
        Largest bin content among all bins and among all histograms plotted
        '''
        d_data           = self._data[var]
        minx, maxx, bins = self._get_binning(var, d_data)

        l_bc_all : list[float] = []
        for name, arr_val in d_data.items():
            label        = self._label_from_name(name)
            arr_wgt      = self._d_wgt[name]
            arr_wgt      = self._normalize_weights(arr_wgt=arr_wgt, var=var, low=minx, high=maxx, n_bins=bins)
            hst          = Hist.new.Reg(bins=bins, start=minx, stop=maxx, name='x').Weight()
            hst.fill(x=arr_val, weight=arr_wgt)
            self._run_plugins(
                arr_val,
                arr_wgt,
                hst,  # type: ignore
                name,
                var,
                minx,
                maxx)

            style = self._get_style_config(var=var, label=label)

            log.debug(f'Style: {style}')
            hst.plot(**style)  # type: ignore

            l_bc_all    += hst.values().tolist()

        max_y = max(l_bc_all)

        return float(max_y)
    # --------------------------------------------
    def _get_style_config(self, var : str, label : str) -> dict[str,str | float]:
        style : dict[str, str | float] = {
            'label'     : label,
            'histtype'  : _DEFAULT_HISTTYPE,
            'linestyle' : _DEFAULT_LINESTYLE}

        d_styling = self._cfg.plots[var].styling
        if label not in d_styling:
            log.debug(f'Styling not specified for {var}/{label}')
            return style

        style.update(d_styling[label].kwargs())
        log.debug(f'Using custom styling for {var}/{label}')

        return style
    # --------------------------------------------
    def _label_from_name(self, name : str) -> str:
        cfg_stats = self._cfg.stats
        if cfg_stats is None or cfg_stats.sumw is None:
            return name

        form = cfg_stats.sumw

        arr_wgt  = self._d_wgt[name]
        arr_wgt  = numpy.nan_to_num(arr_wgt, nan=0.0)
        sumw     = numpy.sum(arr_wgt)
        nentries = form.format(sumw)

        return f'{name:<15}{nentries:<10}'
    # --------------------------------------------
    def _normalize_weights(
            self,
            arr_wgt : numpy.ndarray,
            var     : str,
            low     : float,
            high    : float,
            n_bins  : int) -> numpy.ndarray:
        '''
        Parameters
        --------------
        arr_wgt : Array of weights
        var     : Plotting variable, needed to access normalization flag
        low     : Lower bound of the histogram
        high    : Upper bound of the histogram
        n_bins  : Number of bins of the histogram

        Returns
        --------------
        Array of weights, normalized to 1 or not
        '''
        if not self._cfg.plots[var].normalized:
            log.debug(f'Not normalizing for variable: {var}')
            return arr_wgt

        log.debug(f'Normalizing for variable: {var}')
        bw      = (high - low) / n_bins
        sum_wgt = float(numpy.sum(arr_wgt))
        area    : float = bw * sum_wgt
        arr_wgt = arr_wgt / area

        return arr_wgt
    # --------------------------------------------
    def _style_plot(self, var : str, max_y : float) -> None:
        cfg_plot = self._cfg.plots[var]

        xname, yname = self._get_labels(var)
        plt.xlabel(xname)
        plt.ylabel(yname)
        plt.yscale(cfg_plot.yscale)
        if cfg_plot.yscale == 'linear':
            plt.ylim(bottom=0)

        title = self._title
        if cfg_plot.title is not None:
            this_title = cfg_plot.title
            title += f'\n {this_title}'

        title = title.lstrip('\n')

        plt.ylim(top=_YLIM_MARGIN * max_y)
        plt.legend()
        plt.title(title)
    # --------------------------------------------
    def _plot_lines(self, var : str) -> None:
        '''
        Will plot vertical lines for some variables

        var (str) : name of variable
        '''
        cfg_plot = self._cfg.plots[var]
        if cfg_plot.vline is not None:
            plt.axvline(**cfg_plot.vline.kwargs())  # type: ignore
    # --------------------------------------------
    def run(self) -> None:
        '''
        Will run plotting
        '''

        fig_size = self._get_fig_size()
        for var in self._cfg.plots:
            self._title = ''
            fig, _= plt.subplots(figsize=fig_size)
            max_y = self._plot_var(var)
            self._style_plot(var, max_y)
            self._plot_lines(var)
            self._save_plot(var=var, fig=fig)
# --------------------------------------------

