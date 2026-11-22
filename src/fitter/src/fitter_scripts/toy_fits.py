'''
Module with helper functions for fitter CLI
'''

import os
import pandas as pnd

from pathlib      import Path
from typing       import Final
from rx_common    import Qsq, Project, Trigger
from fitter       import Systematic
from fitter       import ToyPlotter, ToyPlotterConf
from fitter       import YieldGrid
from dmu          import LogStore
from dmu.plotting import SavingConf

log=LogStore.add_logger('fitter_scripts:toy_fits')

_ANADIR : Final[Path] = Path(os.environ['ANADIR'])
# -----------------------------------
def _df_from_path(path : Path, offset : int) -> tuple[pnd.DataFrame, int]:
    '''Load toy fit parameter DataFrame from a parquet file and adjust toy indices.

    Parameters
    ----------
    path   : Path
        Path to the parquet file.
    offset : int
        Number of entries accumulated so far (excluding current path's entries)

    Returns
    -------
    pnd.DataFrame
        DataFrame with updated toy indices.
    '''
    df             = pnd.read_parquet(path)
    indexes, itoys = pnd.factorize(df['Toy'], sort = True)
    df['Toy']      = indexes + offset

    return df, itoys.size
# -----------------------------------
def load_toys_df(
    missing_ok : bool,
    syst       : Systematic,
    q2bin      : Qsq) -> pnd.DataFrame:
    '''
    Load parameter information associated with toy fits into a DataFrame.

    Parameters
    ----------
    syst : Systematic
        Systematic variation associated with the toy fits.
    q2bin : Qsq
        $q^2$ bin for the analysis.
    missing_ok: bool
        If true will not raise on dataframes with missing toys

    Returns
    -------
    pnd.DataFrame
        Concatenated DataFrame containing parameter information from all matching toy fit parquet files.

    Raises
    ------
    ValueError
        If no matching parquet files are found in the toy directory.

    ValueError
        - On missing ANADIR environment variable
        - On job dataframes with missing toys
    '''
    ana_dir = Path(os.environ['ANADIR'])
    toy_dir = ana_dir / f'systematics/{syst}'
    path_gen= toy_dir.glob(f'{q2bin}_*.parquet')
    paths   = sorted(path_gen)

    if not paths:
        raise ValueError(f'No paths found in: {toy_dir}')

    ntoys_now              = 0
    ntoys_ref : int | None = None
    dfs : list[pnd.DataFrame] = []
    for path in paths:
        df, these_toys = _df_from_path(path=path, offset=ntoys_now)
        ntoys_now     += these_toys
        dfs.append(df)

        if ntoys_ref is None:
            ntoys_ref = these_toys
            continue

        ntoys_ref    = these_toys
        missing_toys = ntoys_ref != these_toys
        if not missing_toys:
            continue

        if missing_ok:
            log.warning(f'''Number of toys changed at {path}: {ntoys_ref} -> {these_toys}''')
        else:
            raise ValueError(f'''Number of toys changed at {path}: {ntoys_ref} -> {these_toys}''')

    return pnd.concat(dfs, ignore_index = True)
# ----------------------
def plot_toys(
    syst : Systematic,
    q2bin: Qsq,
    proj : Project   ):
    '''
    Plots distributions from toy fits
    '''
    try:
        df  = load_toys_df(syst = syst, q2bin = q2bin, missing_ok=True)
        cfg = ToyPlotterConf.from_package(package='fitter_data', loc=f'toys/plots/{proj}_{q2bin}.yaml')
    except Exception:
        log.warning(f'Cannot find either configuration or toy dataframes for: {syst}/{q2bin}/{proj}')
        return

    log.info(f'Plotting toy dataframes for: {syst}/{q2bin}/{proj}')

    plt_dir = Path(f'toys/{syst}/{proj}_{q2bin}')
    cfg     = cfg.model_copy(update = {
        'saving' : SavingConf(plt_dir = plt_dir)})

    ptr     = ToyPlotter(df=df, cfg=cfg)
    summary = ptr.plot()

    ana_dir   = Path(os.environ['ANADIR'])
    json_path = ana_dir / plt_dir / 'summary.json'

    summary.to_json(path = json_path)
# ----------------------
def save_grid_plot(
    grid : YieldGrid,
    kind : str,
    name : str):
    '''
    Parameters
    -----------------
    grid: Object holding yields in grid
    name: Name of file where grid plot will be saved
    '''
    from rx_plotter import GridPlotter

    out_path = _ANADIR / f'yields/rare/{kind}/{name}.png'

    ptr  = GridPlotter(grid = grid)
    ptr.plot(path = out_path, randomize = False)

    out_path = out_path.with_suffix('.json')
    grid.to_json(path = out_path)
# ----------------------
def get_signal_grid(
    trig : Trigger,
    q2bin: Qsq,
    name : str,
    proc : int,
    cmb  : float,
    prc  : float) -> tuple[YieldGrid, Path]:
    '''
    Returns
    ---------------
    Tuple with yield grid and path to directory where outputs are saved
    '''
    from fitter     import YieldCalculator
    from rx_common  import Cut, Cuts
    from rx_common  import WorkingPoint
    from ROOT       import EnableImplicitMT

    if proc > 1:
        log.info(f'Using {proc} threads')
        EnableImplicitMT(proc)

    cmb_obj = Cut(cut = Cuts.cmb, val = cmb, var = 'mva_cmb')
    prc_obj = Cut(cut = Cuts.prc, val = prc, var = 'mva_prc')
    wpt     = WorkingPoint(root = [cmb_obj, prc_obj])

    cal = YieldCalculator(
        name    = name,
        wp      = wpt,
        q2bin   = q2bin, # for tests, should be rare otherwise
        trigger = trig)

    grid = cal.calculate()

    return grid, cal.path
# ----------------------
