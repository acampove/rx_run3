'''
Module containing CVDiagnostics class
'''
import os

import numpy
import matplotlib
import matplotlib.pyplot as plt
import pandas            as pnd

from typing                  import Final
from scipy.stats             import kendalltau
from ROOT                    import RDF
from dmu.ml.cv_classifier    import CVClassifier
from dmu.ml.cv_predict       import CVPredict
from dmu.logging.log_store   import LogStore
from dmu.plotting.plotter_1d import Plotter1D as Plotter

from .configs                import CorrelationMethod
from .configs                import CVDiagnosticsConf

NPA = numpy.ndarray
Axis= matplotlib.axes._axes.Axes
log = LogStore.add_logger('dmu:ml:cv_diagnostics')
# -------------------------
_DEFAULT_XLABELSIZE : Final[int] = 30
'''Default font size of x axis labels in correlation plots'''

_DEFAULT_ROTATION : Final[int] = 30
'''Default rotation angle of x axis labels in correlation plots'''
# -------------------------
class CVDiagnostics:
    '''
    Class meant to rundiagnostics on classifier

    Correlations
    ------------------
    Will calculate correlations between features + signal probability and some external target variable specified in the config
    '''
    # -------------------------
    def __init__(
        self,
        models : list[CVClassifier],
        rdf    : RDF.RNode,
        cfg    : CVDiagnosticsConf):

        self._l_model  = models
        self._cfg      = cfg
        self._rdf      = rdf
        self._features = self._get_features()
        self._d_xlab   = self._get_xlabels()
    # -------------------------
    @property
    def target(self) -> str:
        '''
        Returns the name of the target column, from the configuration
        '''
        return self._cfg.correlations.target.name
    # -------------------------
    def _get_features(self) -> list[str]:
        '''
        Returns the names of the features used in the training, from the model configuration

        All models contain the same features, so only the first one is consulted
        '''
        cfg      = self._l_model[0].cfg
        features = cfg.training.features

        return features
    # -------------------------
    def _get_xlabels(self) -> dict[str, str]:
        '''
        Returns the mapping from variable name to the label to use in the x axis of the plots

        The labels are extracted from the plot configuration of the features
        and of the target overlay
        '''
        cfg   = self._l_model[0].cfg
        plots = cfg.plotting.features.plots

        d_lab = {}
        for var_id, plot in plots.items():
            labels = plot.labels
            if labels is None:
                raise ValueError(f'No labels found for feature: {var_id}')

            d_lab[var_id] = labels[0]

        target = self.target
        overlay= self._cfg.correlations.target.overlay
        if overlay is None:
            xlabel = target
        else:
            plot   = overlay.plots[target]
            labels = plot.labels
            if labels is None:
                raise ValueError(f'No labels found for target overlay: {target}')

            xlabel = labels[0]

        d_lab[target]  = xlabel
        d_lab['score'] = 'score'

        d_lab = { var_id : var_name.replace('MeV', '') for var_id, var_name in d_lab.items() }

        return d_lab
    # -------------------------
    def _add_columns(self, rdf : RDF.RNode) -> RDF.RNode:
        '''
        Applies the column definitions from the model configuration and returns the updated dataframe
        '''
        cfg     = self._l_model[0].cfg
        dataset = cfg.dataset
        d_def   = None if dataset is None else dataset.define
        if d_def is None:
            log.debug('No definitions found in model configuration')
            return rdf

        for var, expr in d_def.items():
            rdf = rdf.Define(var, expr)

        return rdf
    # -------------------------
    def _get_scores(self) -> NPA:
        '''
        Returns the array of scores, either from the models or from a column in the dataframe
        '''
        name = self._cfg.score_from_rdf
        if name is None:
            log.debug('Using score from model')
            prd = CVPredict(models=self._l_model, rdf = self._rdf)

            return prd.predict()

        log.debug(f'Picking up score from dataframe, column: {name}')
        arr_score = self._rdf.AsNumpy([name])[name]

        return arr_score
    # -------------------------
    def _get_arrays(self) -> dict[str, NPA]:
        '''
        Returns the values of the features and target in the dataframe, together with the scores
        '''
        rdf     = self._add_columns(self._rdf)
        columns = [ name for name in rdf.GetColumnNames() ]

        missing = False
        features= self._features + [self.target]
        for feature in features:
            if feature not in columns:
                log.error(f'{"Missing":<20}{feature}')
                missing = True

        if missing:
            raise ValueError('Columns missing')

        arrays         = rdf.AsNumpy(features)
        arrays['score']= self._get_scores()

        return arrays
    # -------------------------
    def _run_correlations(self, method : CorrelationMethod, ax : Axis) -> Axis:
        '''
        For given method:

        - Calculates the correlations of the features and score with the target
        - Plots correlations
        '''
        d_arr      = self._get_arrays()
        arr_target = d_arr[self.target]

        d_corr = {}
        for name, arr_val in d_arr.items():
            if name == self.target:
                continue

            d_corr[name] = self._calculate_correlations(var=arr_val, target=arr_target, method=method)

        ax = self._plot_correlations(d_corr=d_corr, method=method, ax=ax)

        return ax
    # -------------------------
    def _plot_correlations(self, d_corr : dict[str, float], method : CorrelationMethod, ax : Axis) -> Axis:
        '''
        Plots the correlations for one method, on the given axes
        '''
        df             = pnd.DataFrame.from_dict(d_corr, orient="index", columns=[method])
        df['variable'] = df.index.map(self._d_xlab)

        figure  = self._cfg.correlations.figure
        ax      = df.plot(x='variable', y=method,label=method, figsize=figure.size, ax=ax)

        # Needed to show all labels on x axis
        plt.xticks(ticks=range(len(df)), labels=df.variable)
        xlabsize= _DEFAULT_XLABELSIZE if figure.xlabelsize is None else figure.xlabelsize

        ax.tick_params(axis='x', labelsize=xlabsize)

        return ax
    # -------------------------
    def _save_plot(self) -> None:
        '''
        Saves the correlation plot
        '''
        plot_dir = self._cfg.output
        os.makedirs(plot_dir, exist_ok=True)

        plot_path = plot_dir / 'correlations.png'
        log.info(f'Saving to: {plot_path}')

        figure = self._cfg.correlations.figure
        title  = figure.title

        rotation = _DEFAULT_ROTATION if figure.rotate is None else figure.rotate

        plt.ylim(-1, +1)
        plt.title(title)
        plt.xlabel('')
        plt.ylabel('Correlation')
        plt.grid()
        plt.xticks(rotation=rotation)
        plt.tight_layout()
        plt.savefig(plot_path)
        plt.close()
    # -------------------------
    def _remove_nans(self, var : NPA, tgt : NPA) -> tuple[NPA, NPA]:
        '''
        Removes the entries where either of the two arrays has a NaN
        '''
        arr_nan_var = numpy.isnan(var)
        arr_nan_tgt = numpy.isnan(tgt)
        arr_is_nan  = numpy.logical_or(arr_nan_var, arr_nan_tgt)
        arr_not_nan = numpy.logical_not(arr_is_nan)

        var         = var[arr_not_nan]
        tgt         = tgt[arr_not_nan]

        return var, tgt
    # -------------------------
    def _calculate_correlations(self, var : NPA, target : NPA, method : CorrelationMethod) -> float:
        '''
        Calculates the correlation coefficient between one variable and the target

        Parameters
        -------------
        var    : Values of the variable
        target : Values of the target
        method : Correlation coefficient to calculate
        '''
        var, target = self._remove_nans(var, target)

        if method == CorrelationMethod.pearson:
            mat         = numpy.corrcoef(var, target)

            return mat[0,1]

        if method == CorrelationMethod.kendall_tau:
            tau, _ = kendalltau(var, target)

            return tau

        raise NotImplementedError(f'Correlation coefficient {method} not implemented')
    # -------------------------
    def _plot_cutflow(self) -> None:
        '''
        Plot the target column for different values of working point
        '''
        overlay = self._cfg.correlations.target.overlay
        if overlay is None or overlay.wp is None:
            log.debug('Not plotting cutflow of target distribution')
            return

        arr_score  = self._get_scores()
        arr_target = self._rdf.AsNumpy([self.target])[self.target]
        rdf        = RDF.FromNumpy({'Score' : arr_score, self.target : arr_target})

        d_rdf : dict[str, RDF.RNode] = {}
        for wp in overlay.wp:
            name        = f'WP > {wp:.2}'
            expr        = f'Score > {wp:.3}'
            d_rdf[name] = rdf.Filter(expr)

        cfg_plt = overlay.to_config_1d()

        ptr=Plotter(d_rdf=d_rdf, cfg=cfg_plt)
        ptr.run()
    # -------------------------
    def run(self) -> None:
        '''
        Runs diagnostics
        '''
        ax = None
        for method in self._cfg.correlations.methods:
            ax = self._run_correlations(method=method, ax=ax)

        self._save_plot()

        self._plot_cutflow()
# -------------------------
