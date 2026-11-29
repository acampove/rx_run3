'''
Module holding pydantic models defining the configuration
of the classes in the ml subpackage
'''

from enum                        import StrEnum, auto
from pathlib                     import Path
from typing                      import Annotated

from pydantic                    import BaseModel
from pydantic                    import Field
from pydantic_extra_types.color  import Color
from dmu                         import LogStore
from dmu.generic                 import Serializable
from dmu.plotting                import Config1D
from dmu.plotting                import GenericConf
from dmu.plotting                import PlotConf
from dmu.plotting                import SavingConf as PlotSavingConf
from rx_common                   import Qsq

log = LogStore.add_logger('dmu:ml:configs')

HyperValue = bool | int | float | str
'''
Type of a single hyperparameter value, matching the types
accepted by scikit-learn classifiers
'''

class HyperParameter(StrEnum):
    '''
    Names of the hyperparameters accepted by the scikit-learn classifier
    '''
    loss              = auto()
    learning_rate     = auto()
    subsample         = auto()
    n_estimators      = auto()
    max_depth         = auto()
    max_features      = auto()
    min_samples_split = auto()
    min_samples_leaf  = auto()
# --------------------------------------
class SampleConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration specific to one sample kind, e.g. sig or bkg
    '''
    definitions : dict[str,str] | None = None
    '''Mapping from new column name to the expression defining it, sample specific'''
# --------------------------------------
class DatasetConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of the dataset used for training
    '''
    define  : dict[str,str] | None = None
    '''Mapping from new column name to the expression defining it, common to all samples'''

    nan     : dict[str, float] | None = None
    '''Mapping from column name to the value used to replace NaNs'''

    samples : dict[str, SampleConf] | None = None
    '''Mapping from sample kind to its specific configuration'''
# --------------------------------------
class TrainingConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of the classifier training
    '''
    features : list[str]
    '''Names of the columns used as training features'''

    nfold    : Annotated[int, Field(ge = 1)]
    '''Number of folds used in the cross validation'''

    rdm_stat : int
    '''Random state used to shuffle data before splitting it in folds'''

    hyper    : dict[HyperParameter, HyperValue]
    '''Hyperparameters passed to the scikit-learn classifier'''
# --------------------------------------
def versioned_path(
    path    : str,
    version : str,
    q2bin   : str,
    ana_dir : Path) -> Path:
    '''
    Replaces the VERSION placeholder in the path with version/q2bin and makes it absolute

    path   : Path template containing a VERSION placeholder
    version: Version used to replace the placeholder
    q2bin  : q2 bin used to replace the placeholder
    ana_dir: Base directory for the absolute path

    Returns
    -------------
    Absolute path with the placeholder replaced
    '''
    if 'VERSION' not in path:
        log.error(f'VERSION expected in: {path}')
        raise ValueError(f'VERSION expected in: {path}')

    replacement = f'{version}/{q2bin}'

    path = path.replace('VERSION', replacement)

    return ana_dir / path
# --------------------------------------
class SavingConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of where training output is stored
    '''
    output : Path
    '''Directory where the training output will be stored'''
    # --------------------------------------
    def with_version(self, version : str, q2bin : Qsq, ana_dir : Path) -> 'SavingConf':
        '''
        Returns a copy with the VERSION placeholder in the output path replaced
        and the path made absolute

        version: Version used to replace the placeholder
        q2bin  : q2 bin used to replace the placeholder
        ana_dir: Base directory for the absolute path

        Returns
        -------------
        Copy of the model with the overridden path
        '''
        output = versioned_path(
            path    = str(self.output),
            version = version,
            q2bin   = q2bin,
            ana_dir = ana_dir)

        cfg = SavingConf(output = output)

        return cfg
# --------------------------------------
class AnnotationConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of annotations on ROC plots
    '''
    sig_eff : list[Annotated[float, Field(ge = 0.0, le = 1.0)]] | None = None
    '''Signal efficiencies at which scores will be annotated'''

    form    : str = '{}'
    '''Format string used to print the annotated score'''

    color   : Color = Color('black')
    '''Color of the markers and annotations'''

    xoff    : int = 0
    '''Offset in x of the annotation text'''

    yoff    : int = -20
    '''Offset in y of the annotation text'''

    size    : Annotated[int, Field(ge = 1)] = 20
    '''Font size of the annotation text'''
# --------------------------------------
class RocConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration used to plot ROC curves
    '''
    low      : tuple[float, float] | None = None
    '''Lower bounds in x and y of the ROC plot canvas'''

    high     : tuple[float, float] | None = None
    '''Upper bounds in x and y of the ROC plot canvas'''

    annotate : AnnotationConf | None = None
    '''Configuration of the annotations on the ROC plot'''
# --------------------------------------
class CorrelationConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration used to plot correlation matrices
    '''
    labels      : list[str] | None = None
    '''Labels of the variables, in the order they appear in the matrix'''

    title       : str | None = None
    '''Title of the plot'''

    label_angle : int | None = None
    '''Rotation angle of the x axis labels'''

    upper       : bool | None = None
    '''Whether to plot only the upper half of the matrix'''

    zrange      : tuple[float, float] | None = None
    '''Range of the color scale'''

    size        : tuple[int, int] | None = None
    '''Size of the canvas'''

    format      : str | None = None
    '''Format string used to print the correlation coefficients'''

    fontsize    : int | None = None
    '''Font size of the printed correlation coefficients'''

    mask_value  : float | None = None
    '''Values below this threshold will be masked in the matrix'''
# --------------------------------------
class PlottingConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding plotting configuration for the training
    '''
    features    : Config1D
    '''Configuration used to plot the training features'''

    roc         : RocConf | None = None
    '''Configuration used to plot ROC curves'''

    correlation : CorrelationConf | None = None
    '''Configuration used to plot correlation matrices'''
# --------------------------------------
class FigureConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of the canvas used for diagnostics plots
    '''
    size       : tuple[int, int]
    '''Size of the canvas'''

    title      : str | None = None
    '''Title of the plot'''

    xlabelsize : int | None = None
    '''Font size of the x axis labels'''

    rotate     : int | None = None
    '''Rotation angle of the x axis labels'''
# --------------------------------------
class TargetOverlayConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of the overlay of the target variable
    at different working points
    '''
    general : GenericConf
    '''General canvas configuration'''

    saving  : PlotSavingConf
    '''Configuration for where and how plots are saved'''

    plots   : dict[str, PlotConf]
    '''Mapping from variable name to its plot configuration'''

    wp : list[Annotated[float, Field(ge = 0.0, le = 1.0)]] | None = None
    '''Working points used to filter the data before overlaying it'''
    # --------------------------------------
    def with_version(self, version : str, q2bin : Qsq, ana_dir : Path) -> 'TargetOverlayConf':
        '''
        Returns a copy with the VERSION placeholder in the plot directory replaced
        and the path made absolute

        version: Version used to replace the placeholder
        q2bin  : q2 bin used to replace the placeholder
        ana_dir: Base directory for the absolute path

        Returns
        -------------
        Copy of the model with the overridden path
        '''
        plt_dir = versioned_path(
            path    = str(self.saving.plt_dir),
            version = version,
            q2bin   = q2bin,
            ana_dir = ana_dir)

        saving = PlotSavingConf(plt_dir = plt_dir)

        return self.model_copy(update = {'saving' : saving})
    # --------------------------------------
    def to_config_1d(self) -> Config1D:
        '''
        Composes the Config1D used to plot the overlay, from the fields of this configuration

        Returns
        -------------
        Configuration to be used by the Plotter1D tool
        '''
        return Config1D(
                saving  = self.saving,
                plots   = self.plots,
                general = self.general)
# --------------------------------------
class TargetConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of the target variable used in diagnostics
    '''
    name    : str
    '''Name of the column used as target'''

    overlay : TargetOverlayConf | None = None
    '''Configuration of the overlay of the target at different working points'''
# --------------------------------------
class CorrelationMethod(StrEnum):
    '''
    Correlation coefficients that can be calculated
    '''
    pearson     = 'Pearson'
    kendall_tau = 'Kendall-$\\tau$'
# --------------------------------------
class CorrelationsConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of the correlation studies
    '''
    target  : TargetConf
    '''Configuration of the target variable'''

    methods : list[CorrelationMethod]
    '''Correlation coefficients to calculate'''

    figure  : FigureConf
    '''Configuration of the canvas'''
# --------------------------------------
class CVDiagnosticsConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding configuration of the CVDiagnostics tool
    '''
    output       : Path
    '''Directory where the diagnostics plots will be stored'''

    correlations : CorrelationsConf
    '''Configuration of the correlation studies'''

    score_from_rdf : str | None = None
    '''Name of the column holding the score, when it comes from the dataframe instead of the models'''
    # --------------------------------------
    def with_version(self, version : str, q2bin : Qsq, ana_dir : Path) -> 'CVDiagnosticsConf':
        '''
        Returns a copy with the VERSION placeholders in its paths replaced
        and the paths made absolute

        version: Version used to replace the placeholder
        q2bin  : q2 bin used to replace the placeholder
        ana_dir: Base directory for the absolute path

        Returns
        -------------
        Copy of the model with the overridden paths
        '''
        correlations = self.correlations
        if correlations is None:
            log.debug('No correlations section found in configuration')

            return self

        output = versioned_path(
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
# --------------------------------------
class TrainMVAConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding the configuration used by the TrainMva tool
    '''
    dataset     : DatasetConf | None = None
    '''Configuration of the dataset'''

    training    : TrainingConf
    '''Configuration of the training'''

    saving      : SavingConf
    '''Configuration of where the output is stored'''

    plotting    : PlottingConf
    '''Configuration of the plots made after the training'''

    diagnostics : CVDiagnosticsConf | None = None
    '''Configuration of the diagnostics made after the training'''
