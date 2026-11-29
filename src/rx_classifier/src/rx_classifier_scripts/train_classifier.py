'''
Script in charge of training classifier
'''
import glob
import os
import tempfile

import matplotlib.pyplot as plt
import mplhep
import ROOT
import tyro

import dmu.generic.utilities as gut

from pathlib              import Path
from typing               import Final, Literal

from ROOT                 import RDF, RDataFrame, kWarning
from rx_classifier        import ClassifierConf
from rx_classifier        import ClassifierSample
from rx_classifier        import TrainToolConf
from rx_common            import Component
from rx_common            import Trigger
from rx_data.rdf_getter   import RDFGetter
from rx_selection         import selection as sel

from dmu.logging.log_store import LogStore
from dmu.ml.train_mva      import TrainMva
from dmu.rdataframe        import utilities as rut

ROOT.gErrorIgnoreLevel = kWarning
log = LogStore.add_logger('rx_classifier:train_classifier')

SampleKind = Literal['sig', 'bkg']
'''Kinds of samples used in the training'''

_SCRATCH : Final[tempfile.TemporaryDirectory[str]] = tempfile.TemporaryDirectory(prefix = 'rx_classifier_')
'''Directory that owns the merged samples, recursively removed when the process exits'''

_CACHE : Final[Path] = Path(_SCRATCH.name)
'''Scratch directory the merged samples are written to, they cannot go to ANADIR'''
# -------------------------------------
def _load_config(tool : TrainToolConf) -> ClassifierConf:
    '''
    Loads the YAML configuration, validates it and overrides its paths

    tool: Configuration of the training tool
    '''
    loc     = f'classification/{tool.project}/{tool.version}/{tool.cfg_name}.yaml'
    ana_dir = Path(os.environ['ANADIR'])

    cfg         = ClassifierConf.from_package(package = 'rx_classifier_data', loc = loc)
    saving      = cfg.saving.with_version(
        version = tool.version,
        q2bin   = tool.q2bin,
        ana_dir = ana_dir)
    diagnostics = None if cfg.diagnostics is None else cfg.diagnostics.with_version(
        version = tool.version,
        q2bin   = tool.q2bin,
        ana_dir = ana_dir)

    return cfg.model_copy(update = {'saving' : saving, 'diagnostics' : diagnostics})
# -------------------------------------
def _initialize(tool : TrainToolConf) -> None:
    '''
    Sets the logging levels and the plotting style

    tool: Configuration of the training tool
    '''
    LogStore.set_level('rx_classifier:train_classifier', tool.log_level)
    LogStore.set_level('dmu:ml:train_mva'              , tool.log_level)
    LogStore.set_level('dmu:plotting:Plotter1D'        , tool.log_level)

    plt.style.use(mplhep.style.LHCb2)
# -------------------------------------
def _check_existing_model(cfg : ClassifierConf, tool : TrainToolConf) -> None:
    '''
    Raises an exception if models are found in the output directory, to avoid overriding them

    cfg : Configuration of the training
    tool: Configuration of the training tool
    '''
    if tool.plot_only:
        log.debug('Plot only mode, not checking for existing models')
        return

    out_dir = cfg.saving.output

    l_model = glob.glob(str(out_dir / 'model_*.pkl'))
    if not l_model:
        return

    for model in l_model:
        log.info(model)

    log.error('Found already existing models')
    raise ValueError('Already found models')
# -------------------------------------
def _merge_dataframes(
    d_rdf : dict[str, RDF.RNode],
    kind  : SampleKind) -> RDF.RNode:
    '''
    Takes list of dataframes, one for a different sample, after selection

    d_rdf: Dictionary mapping sample names to ROOT dataframes to merge
    kind : Type of sample, e.g. sig, bkg
    '''

    for sample, rdf, in d_rdf.items():
        fpath = _CACHE / f'{kind}_{sample}.root'
        nevt  = rdf.Count().GetValue()
        if nevt == 0:
            log.warning(f'Dataset {sample} empty, not saving it')
            continue

        fpath.unlink(missing_ok = True)

        log.info(f'Saving temporary file to: {fpath}')
        rdf.Snapshot('tree', str(fpath))

    rdf = RDataFrame('tree', str(_CACHE / f'{kind}_*.root'))

    return rdf
# -------------------------------------
def _get_sample_settings(
    kind : SampleKind,
    cfg  : ClassifierConf) -> ClassifierSample:
    '''
    Returns the configuration of one sample kind

    kind: Kind of sample, e.g. sig, bkg
    cfg : Configuration of the training
    '''
    samples = cfg.dataset.samples
    if samples is None or kind not in samples:
        log.error(f'No configuration found for sample: {kind}')
        raise ValueError(f'No configuration found for sample: {kind}')

    return samples[kind]
# -------------------------------------
def _get_rdf(
    kind : SampleKind,
    cfg  : ClassifierConf,
    tool : TrainToolConf) -> RDF.RNode:
    '''
    Will load and return ROOT dataframe

    kind: Kind of dataset to find in config input section
    cfg : Configuration of the training
    tool: Configuration of the training tool
    '''
    log.info(f'Getting dataframe for {kind}')

    d_sam   = _get_sample_settings(kind = kind, cfg = cfg)
    sample  = d_sam.sample
    trigger = d_sam.trigger

    if isinstance(sample, Component):
        sample = [sample]

    d_rdf = {
        str(sname) : _get_sample_rdf(
            sample  = sname,
            trigger = trigger,
            kind    = kind,
            cfg     = cfg,
            tool    = tool) for sname in sample}

    rdf = _merge_dataframes(d_rdf = d_rdf, kind = kind)

    return rdf
# -------------------------------------
def _get_sample_rdf(
    sample  : Component,
    trigger : Trigger,
    kind    : SampleKind,
    cfg     : ClassifierConf,
    tool    : TrainToolConf) -> RDF.RNode:
    '''
    Will get the dataframe for one sample, after applying the selection

    sample : Name of the sample
    trigger: HLT trigger associated to the sample
    kind   : Kind of sample, e.g. sig, bkg
    cfg    : Configuration of the training
    tool   : Configuration of the training tool
    '''
    gtr = RDFGetter(sample = sample, trigger = trigger)
    rdf = gtr.get_rdf(per_file = False)

    rdf = _apply_selection(
        rdf    = rdf,
        sample = sample,
        kind   = kind,
        cfg    = cfg,
        tool   = tool)

    _save_cutflow(rdf = rdf, sample = sample, kind = kind, cfg = cfg)

    return rdf
# -------------------------------------
def _apply_selection(
    rdf    : RDF.RNode,
    sample : Component,
    kind   : SampleKind,
    cfg    : ClassifierConf,
    tool   : TrainToolConf) -> RDF.RNode:
    '''
    Applies the selection to one sample and returns the updated dataframe

    - The selection is obtained from rx_selection, using the sample trigger
    - Extra cuts can be provided in the configuration, overriding the defaults

    rdf    : Dataframe to filter
    sample : Name of the sample
    kind   : Kind of sample, e.g. sig, bkg
    cfg    : Configuration of the training
    tool   : Configuration of the training tool
    '''
    log.info(f'Applying selection to: {sample} ({kind})')
    trigger = _get_sample_settings(kind = kind, cfg = cfg).trigger

    d_sel = {
        str(name) : cut for name, cut in sel.selection(
            trigger = trigger,
            q2bin   = tool.q2bin,
            process = sample).items()}
    d_cut = _get_overriding_selection(kind = kind, cfg = cfg, tool = tool)
    d_sel.update(d_cut)

    _save_selection(cuts = d_sel, sample = sample, kind = kind, cfg = cfg)

    for cut_name, cut_expr in d_sel.items():
        log.debug(f'{cut_name:<30}{cut_expr}')
        rdf = rdf.Filter(cut_expr, cut_name)

    log.info(f'Cutflow for: {kind}')

    return rdf
# -------------------------------------
def _save_cutflow(
    rdf    : RDF.RNode,
    sample : Component,
    kind   : SampleKind,
    cfg    : ClassifierConf) -> None:
    '''
    Saves the cutflow of one sample to a JSON file

    rdf   : Dataframe needed to get the cutflow from
    sample: Sample associated to dataframe
    kind  : E.g. bkg, sig
    cfg   : Configuration of the training
    '''
    log.info(f'Saving cutflow for: {kind}')

    out_dir = cfg.saving.output / 'input'
    os.makedirs(out_dir, exist_ok=True)

    rep = rdf.Report()
    rep.Print()

    df = rut.rdf_report_to_df(rep)

    df.to_json(out_dir / f'cutflow_{kind}_{sample}.json', indent=2)
# -------------------------------------
def _save_selection(
    cuts   : dict[str, str],
    sample : Component,
    kind   : SampleKind,
    cfg    : ClassifierConf) -> None:
    '''
    Saves the selection used to create one training sample

    cuts  : Selection used to create training sample
    sample: Sample name, e.g. Bu_Kee_eq_btosllball05_DPC
    kind  : E.g. bkg, sig
    cfg   : Configuration of the training
    '''
    log.info(f'Saving selection for: {kind}')

    out_dir = cfg.saving.output / 'input'
    os.makedirs(out_dir, exist_ok=True)

    gut.dump_json(
        data      = cuts,
        exists_ok = True,
        path      = out_dir / f'selection_{kind}_{sample}.yaml')
# -------------------------------------
def _get_overriding_selection(
    kind : SampleKind,
    cfg  : ClassifierConf,
    tool : TrainToolConf) -> dict[str, str]:
    '''
    Returns the overriding cuts for one sample kind

    kind: Kind of sample, e.g. sig, bkg
    cfg : Configuration of the training
    tool: Configuration of the training tool
    '''
    selection = cfg.dataset.selection
    if selection is None:
        log.error(f'No selection found in configuration for: {kind}')
        raise ValueError(f'No selection found in configuration for: {kind}')

    d_cut = dict(selection.sig) if kind == 'sig' else dict(selection.bkg)

    if selection.override is None:
        return d_cut

    if tool.q2bin not in selection.override:
        return d_cut

    d_cut.update(selection.override[tool.q2bin])

    return d_cut
# -------------------------------------
def main() -> None:
    '''
    Will train the classifier
    '''
    tool = tyro.cli(TrainToolConf)
    cfg  = _load_config(tool = tool)

    _initialize(tool = tool)

    _check_existing_model(cfg = cfg, tool = tool)

    with RDFGetter.max_entries(value = tool.max_entries):
        rdf_sig = _get_rdf(kind = 'sig', cfg = cfg, tool = tool)
        rdf_bkg = _get_rdf(kind = 'bkg', cfg = cfg, tool = tool)

        cfg_mva = cfg.to_train_mva_conf(q2bin = tool.q2bin)
        trn     = TrainMva(sig = rdf_sig, bkg = rdf_bkg, cfg = cfg_mva)

        with trn.use(nworkers = tool.workers):
            trn.run(
                skip_fit     = tool.plot_only,
                opt_ntrial   = tool.opt_ntrial,
                load_trained = tool.load_trained)
# -------------------------------------
if __name__ == '__main__':
    main()
