'''
Module containing Plotter2D class
'''
import hist
import numpy
import mplhep
import matplotlib.pyplot as plt

from pathlib           import Path
from matplotlib.colors import LogNorm
from hist              import Hist
from ROOT              import RDF
from dmu               import LogStore
from .config           import Config2D, Plot2DConf

log=LogStore.add_logger('dmu:plotting:Plotter2D')
# --------------------------------------------
class Plotter2D:
    '''
    Class used to plot columns in a ROOT dataframe.

    The dataframe is expected to already be filtered and to contain all
    needed columns; this class is responsible for plotting only
    '''
    # --------------------------------------------
    def __init__(self, rdf : RDF.RNode, cfg : Config2D):
        '''
        Parameters:

        rdf : ROOT dataframe, already filtered and with all needed columns
        cfg : Configuration holding binning, ranges, etc
        '''
        self._cfg : Config2D = cfg
        self._rdf : RDF.RNode = rdf
    # --------------------------------------------
    def _get_fig_size(self) -> tuple[int,int]:
        '''
        Will read the figure size from the config
        '''
        return self._cfg.general.size
    # --------------------------------------------
    def _get_axis(self, var : str) -> hist.axis.Regular:
        binning = self._cfg.axes[var].binning
        label   = self._cfg.axes[var].label

        if binning.low is None or binning.high is None:
            raise ValueError(f'Either bound is missing in: {binning}')

        axis = hist.axis.Regular(
            binning.n_bins,
            binning.low,
            binning.high,
            name  = label,
            label = label)

        return axis
    # --------------------------------------------
    def _get_data(self, varx : str, vary : str) -> tuple[numpy.ndarray, numpy.ndarray]:
        d_data = self._rdf.AsNumpy([varx, vary])
        arr_x  = d_data[varx]
        arr_y  = d_data[vary]

        return arr_x, arr_y
    # --------------------------------------------
    def _get_dataset_weights(self, wgt_name : str|None) -> numpy.ndarray|None:
        if wgt_name is None:
            log.debug('Skipping weights')
            return None

        log.debug(f'Adding weights form column {wgt_name}')
        arr_wgt  = self._rdf.AsNumpy([wgt_name])[wgt_name]

        return arr_wgt
    # --------------------------------------------
    def _plot_vars(self, plot : Plot2DConf) -> None:
        log.info(f'Plotting {plot.varx} vs {plot.vary} with weights {plot.wgt}')

        ax_x         = self._get_axis(plot.varx)
        ax_y         = self._get_axis(plot.vary)
        arr_x, arr_y = self._get_data(plot.varx, plot.vary)

        arr_w = self._get_dataset_weights(plot.wgt)
        hst   = Hist(ax_x, ax_y) # type: ignore[bad-argument-type]
        hst.fill(arr_x, arr_y, weight=arr_w)

        if hst.values().sum() == 0:
            log.warning('Empty histogram, not using log scale')
            mplhep.hist2dplot(hst)
            return

        if plot.log:
            mplhep.hist2dplot(hst, norm=LogNorm())
        else:
            mplhep.hist2dplot(hst)
    # --------------------------------------------
    def _save_plot(self, name : str, fig : plt.Figure) -> Path:
        '''
        Parameters
        -----------------
        name (str)       : Name of the output file
        fig (Figure)     : Figure where the plot is drawn

        Returns
        -----------------
        Path to the saved plot
        '''
        plt_dir = Path(self._cfg.saving.plt_dir)
        plt_dir.mkdir(parents=True, exist_ok=True)

        plot_path = plt_dir / f'{name}.png'
        log.info(f'Saving to: {plot_path}')
        plt.tight_layout()
        plt.savefig(plot_path)
        plt.close(fig)

        return plot_path
    # --------------------------------------------
    def run(self):
        '''
        Will run plotting
        '''

        fig_size = self._get_fig_size()
        for plot in self._cfg.plots_2d:
            fig, _= plt.subplots(figsize=fig_size)
            self._plot_vars(plot)
            self._save_plot(name=plot.name, fig=fig)
# --------------------------------------------
