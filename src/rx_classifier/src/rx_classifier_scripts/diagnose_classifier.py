'''
Script with code used to make diagnostics plots for classifiers
'''
import glob
import os

import joblib
import mplhep
import matplotlib.pyplot as plt

import tyro

from pathlib               import Path
from ROOT                  import RDF
from rx_classifier         import DiagnosticsArgs
from rx_classifier         import DiagnosticsToolConf
from rx_common             import Qsq
from rx_data.rdf_getter    import RDFGetter
from rx_selection          import selection as sel
from dmu.logging.log_store import LogStore
from dmu.ml.configs        import CVDiagnosticsConf
from dmu.ml.cv_classifier  import CVClassifier
from dmu.ml.cv_diagnostics import CVDiagnostics

log = LogStore.add_logger('rx_classifier:diagnose_classifier')
# -------------------------------
# REVIEW: I do not think yo uneed a function for this
def _load_config(args : DiagnosticsArgs) -> DiagnosticsToolConf:
    '''
    Loads the YAML configuration and validates it with the DiagnosticsToolConf model

    args: Configuration of the diagnostics tool
    '''
    loc = f'diagnostics/{args.conf}.yaml'

    return DiagnosticsToolConf.from_package(package = 'rx_classifier_data', loc = loc)
# -------------------------------
def _initialize(args : DiagnosticsArgs) -> None:
    '''
    Sets the log levels and the plotting style

    args: Configuration of the diagnostics tool
    '''
    LogStore.set_level('rx_classifier:diagnose_classifier', args.log_level)
    LogStore.set_level('dmu:ml:cv_diagnostics'           , args.log_level)

    plt.style.use(mplhep.style.LHCb2)
# -------------------------------
def _update_paths(cfg_diag : CVDiagnosticsConf, args : DiagnosticsArgs) -> CVDiagnosticsConf:
    '''
    Updates the output paths and the plot title, from the sample, trigger and q2bin

    cfg_diag: Diagnostics configuration to update
    args    : Configuration of the diagnostics tool
    '''
    plt_dir = f'{cfg_diag.output}/{args.q2bin}/{args.sample}_{args.trigger}'
    cfg_diag= cfg_diag.model_copy(update = {'output' : plt_dir})

    correlations = cfg_diag.correlations
    if correlations is None:
        log.warning('No correlations section found in configuration')

        return cfg_diag

    figure = correlations.figure.model_copy(update = {'title' : f'{args.sample}; {args.q2bin}'})

    overlay = correlations.target.overlay
    if overlay is not None:
        saving  = overlay.saving.model_copy(update = {'plt_dir' : plt_dir})
        overlay = overlay.model_copy(update = {'saving' : saving})
        target  = correlations.target.model_copy(update = {'overlay' : overlay})
        correlations = correlations.model_copy(update = {'target' : target})

    correlations = correlations.model_copy(update = {'figure' : figure})

    return cfg_diag.model_copy(update = {'correlations' : correlations})
# -------------------------------
def _path_to_name(path : Path) -> str:
    '''
    Returns the name of a sample from its YAML file path

    path: Path to the YAML file defining the sample
    '''
    name = path.name
    name = name.replace('.yaml', '')

    return name
# -------------------------------
def _apply_selection(rdf : RDF.RNode, args : DiagnosticsArgs) -> RDF.RNode:
    '''
    Applies the selection to the dataframe and returns the updated dataframe

    rdf : Dataframe to filter
    args: Configuration of the diagnostics tool
    '''
    d_sel = {
        str(name) : cut for name, cut in sel.selection(
            q2bin   = args.q2bin,
            process = args.sample,
            trigger = args.trigger).items()}
    d_sel['bdt'] = 'true'

    for name, cut in d_sel.items():
        rdf = rdf.Filter(cut, name)

    rep = rdf.Report()
    rep.Print()

    return rdf
# -------------------------------
def _get_rdf(args : DiagnosticsArgs, cfg : DiagnosticsToolConf) -> RDF.RNode:
    '''
    Will load and return ROOT dataframe

    args: Configuration of the diagnostics tool
    cfg : Configuration loaded from the data package
    '''
    data_dir = os.environ['DATADIR']

    l_sample = {
        _path_to_name(path = yaml_path) : str(Path(data_dir) / yaml_path) for yaml_path in cfg.samples}

    RDFGetter.samples = l_sample
    gtr = RDFGetter(sample = args.sample, trigger = args.trigger)
    rdf = gtr.get_rdf(per_file = False)

    rdf = _apply_selection(rdf = rdf, args = args)

    if args.max_entries > 0:
        rdf = rdf.Filter(f'rdfentry_ < {args.max_entries}')

    nentries = rdf.Count().GetValue()
    log.info(f'Using {nentries} entries for {args.sample}/{args.trigger}')

    return rdf
# -------------------------------
def _get_model(args : DiagnosticsArgs, cfg : DiagnosticsToolConf) -> list[CVClassifier]:
    '''
    Will load the trained models for the given q2bin

    args: Configuration of the diagnostics tool
    cfg : Configuration loaded from the data package
    '''
    q2bin = Qsq.central if args.q2bin == Qsq.jpsi else args.q2bin

    path_wc = Path(os.environ['MVADIR']) / cfg.sub_dir / q2bin / '*.pkl'
    l_path  = glob.glob(str(path_wc))

    if len(l_path) == 0:
        log.error(f'No Files found in {path_wc}')
        raise FileNotFoundError(f'No Files found in {path_wc}')

    l_model = [joblib.load(path) for path in l_path]

    return l_model
# -------------------------------
def main() -> None:
    '''
    Start here
    '''
    args = tyro.cli(DiagnosticsArgs)

    cfg = _load_config(args = args)

    _initialize(args = args)

    l_model = _get_model(args = args, cfg = cfg)
    rdf     = _get_rdf(args = args, cfg = cfg)

    cfg_diag = _update_paths(cfg_diag = cfg.diagnostics, args = args)

    cvd = CVDiagnostics(
        models = l_model,
        rdf    = rdf,
        cfg    = cfg_diag)
    cvd.run()
# -------------------------------
if __name__ == '__main__':
    main()
