'''
Script used to plot distributions from toy fits
by loading pandas dataframes stored as parquet files
'''
import os
import mplhep

import tyro
import pandas as pnd

from pathlib                 import Path
from typing                  import Final, Annotated
from pydantic                import BaseModel
from tqdm.contrib.concurrent import process_map
from dmu                     import LogStore, LogLevels
from dmu.plotting            import SavingConf
from fitter                  import ToyPlotter, ToyPlotterConf
from fitter                  import ToySummary

log=LogStore.add_logger('fitter:plot_toys')

_TOYS_FILENAME : Final[str] = 'toys.parquet'
'''Name of the parquet file holding toy fit information to plot'''
# ----------------------
class Conf(BaseModel, frozen = True):
    '''
    Configuration controlling the plotting of toy fit distributions
    '''
    version   : Annotated[str       , tyro.conf.arg(aliases=['-v'])]
    '''Version of toy fits, e.g. v2'''

    identifier: Annotated[str       , tyro.conf.arg(aliases=['-i'])] = ''
    '''Identifier of toy, if not passed will do all toys'''

    log_lvl   : Annotated[LogLevels , tyro.conf.arg(aliases=['-l'])] = LogLevels.info
    '''Logging level'''

    nworkers  : Annotated[int       , tyro.conf.arg(aliases=['-n'])] = 1
    '''Number of workers, to process in parallel'''

    dry_run   : Annotated[bool      , tyro.conf.arg(aliases=['-d'])] = False
    '''If true will skip the plotting step'''
# ----------------------
def _set_logs(log_lvl : LogLevels) -> None:
    '''
    Sets the log level of this script and of related tools

    Parameters
    -------------
    log_lvl: Desired logging level
    '''
    LogStore.set_level('fitter:plot_toys', log_lvl)

    if log_lvl < LogLevels.info:
        LogStore.set_level('fitter:toy_plotter', log_lvl)
    else:
        LogStore.set_level('fitter:toy_plotter'  , LogLevels.warning)
        LogStore.set_level('dmu:plotting:Plotter', LogLevels.warning)
# ----------------------
def _get_paths(source_path : Path, identifier : str) -> list[Path]:
    '''
    Parameters
    -------------
    source_path: Path where the search for parquet files is done
    identifier : Substring that the paths must contain, if empty will match all

    Returns
    -------------
    List of paths to parquet files with dataframes
    '''
    log.debug(f'Looking for files in: {source_path}')
    l_path = source_path.rglob(_TOYS_FILENAME)
    l_path = list(l_path)
    l_path.sort()

    if identifier:
        l_path = [ path for path in l_path if identifier in str(path) ]

    npath = len(l_path)
    if npath == 0:
        raise ValueError(f'No paths to {_TOYS_FILENAME} found in {source_path}')

    log.info(f'Found {npath} paths')

    return l_path
# ----------------------
def _run(input_path : Path, cfg : ToyPlotterConf) -> ToySummary:
    '''
    Parameters
    -------------
    input_path: Path to parquet file
    cfg       : Plotting configuration

    Returns
    -------------
    Summary of the toy fit
    '''
    cfg = cfg.model_copy(update = {
        'saving' : SavingConf(plt_dir = input_path.parent/'plots')})

    df  = pnd.read_parquet(input_path)
    ptr = ToyPlotter(df=df, cfg=cfg)

    return ptr.plot()
# ----------------------
def _save_summary(out_dir : Path, summaries : list[ToySummary], stems : list[str]) -> None:
    '''
    This function will save a summary of the fits for all working
    points in a JSON file

    Parameters
    -------------
    out_dir  : Output directory
    summaries: List of toy fit summaries
    stems    : List of names of parquet files that were used to store data to plot
    '''
    for summary, stem in zip(summaries, stems, strict = True):
        summary.to_json(path = out_dir / f'{stem}.json')
# ----------------------
def main():
    '''
    Entry point
    '''
    cfg = tyro.cli(Conf)

    _set_logs(log_lvl=cfg.log_lvl)
    mplhep.style.use('LHCb2')

    plot_cfg = ToyPlotterConf.from_package(package = 'fitter_data', loc = 'toys/plotter.yaml')

    root_dir = Path(os.environ['ANADIR'])
    inpt_dir = root_dir/'fits/data'/cfg.version
    paths    = _get_paths(source_path=inpt_dir, identifier=cfg.identifier)

    log.info('Plotting:')

    if cfg.dry_run:
        return

    summaries = process_map(_run, paths, [plot_cfg]*len(paths), max_workers=cfg.nworkers, ascii=' -')
    stems     = [ path.stem for path in paths ]

    _save_summary(out_dir=inpt_dir, summaries=summaries, stems = stems)
# ----------------------
if __name__ == '__main__':
    main()
