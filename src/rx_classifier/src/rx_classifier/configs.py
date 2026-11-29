'''
Module holding pydantic models defining the configuration
used by the scripts in rx_classifier
'''

from pathlib         import Path
from typing          import Annotated

from pydantic        import BaseModel
from pydantic        import Field
from dmu             import LogLevels
from dmu             import LogStore
from dmu.generic     import Serializable
from dmu.ml.configs  import CorrelationConf
from dmu.ml.configs  import CVDiagnosticsConf
from dmu.ml.configs  import DatasetConf
from dmu.ml.configs  import HyperParameter
from dmu.ml.configs  import HyperValue
from dmu.ml.configs  import PlottingConf
from dmu.ml.configs  import RocConf
from dmu.ml.configs  import SampleConf
from dmu.ml.configs  import SavingConf
from dmu.ml.configs  import TrainingConf
from dmu.ml.configs  import TrainMVAConf
from dmu.ml.configs  import versioned_path
from dmu.plotting    import Config1D
from rx_common       import Component
from rx_common       import Project
from rx_common       import Qsq
from rx_common       import Trigger

log = LogStore.add_logger('rx_classifier:configs')
# --------------------------------------
class ClassifierPaths(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding the location of the ROOT files of one sample
    '''
    file_path : Path
    '''Path to the ROOT files of the sample, can contain wildcards'''

    tree_name : str
    '''Name of the tree in the ROOT files'''
# --------------------------------------
class ClassifierSample(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding rx specific configuration of one sample
    '''
    sample      : Component | list[Component]
    '''Name of the sample, or list of names, used to get the dataframe'''

    trigger     : Trigger
    '''HLT trigger associated to the sample'''

    definitions : dict[str, str] | None = None
    '''Sample specific column definitions'''
# --------------------------------------
class ClassifierSelection(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding the selection used to build the training samples
    '''
    sig      : dict[str, str]
    '''Cuts applied to the signal sample'''

    bkg      : dict[str, str]
    '''Cuts applied to the background sample'''

    override : dict[Qsq, dict[str, str]] | None = None
    '''Additional or overriding cuts, per q2bin'''
# --------------------------------------
class ClassifierDataset(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding rx specific configuration of the dataset
    '''
    paths     : dict[str, ClassifierPaths] | None = None
    '''Mapping from sample kind to the location of its input files'''

    selection : ClassifierSelection | None = None
    '''Selection used to build the training samples'''

    define    : dict[str, str] | None = None
    '''Mapping from new column name to the expression defining it, common to all samples'''

    nan       : dict[str, float] | None = None
    '''Mapping from column name to the value used to replace NaNs'''

    samples   : dict[str, ClassifierSample] | None = None
    '''Mapping from sample kind to its configuration'''
# --------------------------------------
class ClassifierTraining(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding rx specific configuration of the training
    '''
    nfold    : Annotated[int, Field(ge = 1)]
    '''Number of folds used in the cross validation'''

    rdm_stat : int
    '''Random state used to shuffle the data before splitting it in folds'''

    hyper    : dict[str, dict[str, HyperValue]] | None = None
    '''Hyperparameters overriding the common ones, per q2bin'''
# --------------------------------------
class ClassifierSaving(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding rx specific configuration of where the output is stored
    '''
    output : Path
    '''Directory where the output will be stored, contains a VERSION placeholder'''
    # --------------------------------------
    def with_version(self, version : str, q2bin : Qsq, ana_dir : Path) -> 'ClassifierSaving':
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

        saving = ClassifierSaving(output = output)

        return saving
# --------------------------------------
class ClassifierPlotting(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding rx specific plotting configuration
    '''
    features    : Config1D
    '''Configuration used to plot the training features'''

    roc         : RocConf | None = None
    '''Configuration used to plot ROC curves'''

    correlation : CorrelationConf | None = None
    '''Configuration used to plot correlation matrices'''

    val_dir     : str | None = None
    '''Directory where validation plots are stored'''
# --------------------------------------
class ClassifierConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding the configuration used to train classifiers in rx_classifier
    '''
    features    : dict[str, list[str]]
    '''Mapping from q2bin to the features used in the training'''

    hyper       : dict[str, HyperValue] | None = None
    '''Common hyperparameters'''

    dataset     : ClassifierDataset
    '''Configuration of the dataset'''

    training    : ClassifierTraining
    '''Configuration of the training'''

    saving      : ClassifierSaving
    '''Configuration of where the output is stored'''

    plotting    : ClassifierPlotting
    '''Configuration of the plots made after the training'''

    diagnostics : CVDiagnosticsConf | None = None
    '''Configuration of the diagnostics made after the training'''
    # --------------------------------------
    def to_train_mva_conf(self, q2bin : str) -> TrainMVAConf:
        '''
        Composes the TrainMVAConf for one q2bin from the rx configuration

        q2bin: q2 bin used to select the features and hyperparameters

        Returns
        -------------
        Configuration to be used by the TrainMva tool
        '''
        if q2bin not in self.features:
            log.error(f'No features found for: {q2bin}')
            raise ValueError(f'No features found for: {q2bin}')

        hyper = dict(self.hyper) if self.hyper is not None else {}
        if self.training.hyper is not None:
            if q2bin not in self.training.hyper:
                log.error(f'No hyperparameters found for: {q2bin}')
                raise ValueError(f'No hyperparameters found for: {q2bin}')

            hyper.update(self.training.hyper[q2bin])

        hyper = {HyperParameter(key) : val for key, val in hyper.items()}

        samples = None if self.dataset.samples is None else {
                kind : SampleConf(definitions = sample.definitions) for kind, sample in self.dataset.samples.items()
                }

        dataset = DatasetConf(
                define  = self.dataset.define,
                nan     = self.dataset.nan,
                samples = samples)

        training = TrainingConf(
                features = self.features[q2bin],
                nfold    = self.training.nfold,
                rdm_stat = self.training.rdm_stat,
                hyper    = hyper)

        plotting = PlottingConf(
                features    = self.plotting.features,
                roc         = self.plotting.roc,
                correlation = self.plotting.correlation)

        return TrainMVAConf(
                dataset     = dataset,
                training    = training,
                saving      = SavingConf(output = self.saving.output),
                plotting    = plotting,
                diagnostics = self.diagnostics)
# --------------------------------------
class DiagnosticsArgs(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding the arguments used to run the classifier diagnostics
    '''
    sample      : Component
    '''Name of the sample to run the diagnostics on'''

    trigger     : Trigger
    '''HLT trigger associated to the sample'''

    q2bin       : Qsq
    '''q2 bin used for the diagnostics'''

    conf        : str
    '''Name of the diagnostics config file'''

    max_entries : int = -1
    '''Limit for the number of entries in the datasets, -1 for no limit'''

    log_level   : LogLevels = LogLevels.info
    '''Logging level'''
# --------------------------------------
class TrainToolConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding the configuration used to run the classifier training
    '''
    version      : str
    '''Version of the config files'''

    cfg_name     : str
    '''Name of the config file'''

    project      : Project
    '''Project, e.g. rk'''

    q2bin        : Qsq
    '''q2 bin used for the training'''

    opt_ntrial   : Annotated[int, Field(ge = 0)] = 0
    '''Number of tries for the hyperparameter optimization'''

    workers      : Annotated[int, Field(ge = 1)] = 1
    '''Number of processes, if using parallel processing'''

    max_entries  : int = -1
    '''Limit for the number of entries in the datasets, -1 for no limit'''

    log_level    : LogLevels = LogLevels.info
    '''Logging level'''

    plot_only    : bool = False
    '''If True, only plot the feature distributions, without training'''

    load_trained : bool = False
    '''If True, load trained models instead of training new ones'''
# --------------------------------------
class DiagnosticsToolConf(Serializable, BaseModel, frozen=True, strict=True, extra='forbid'):
    '''
    Class holding the configuration used to run diagnostics in rx_classifier
    '''
    sub_dir     : str
    '''Subdirectory in the MVA directory where the models are stored'''

    samples     : list[Path]
    '''Paths, WRT the data directory, of the YAML files defining the samples'''

    diagnostics : CVDiagnosticsConf
    '''Configuration of the diagnostics'''
