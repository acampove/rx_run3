'''
Module with helper functions for fitter CLI
'''

import os
import pandas as pnd

from pathlib   import Path
from rx_common import Project
from rx_common import Qsq
from fitter    import Systematic
from dmu       import LogStore

log=LogStore.add_logger('fitter_scripts:toy_fits')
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
    q2bin      : Qsq,
    project    : Project) -> pnd.DataFrame:
    '''
    Load parameter information associated with toy fits into a DataFrame.

    Parameters
    ----------
    syst : Systematic
        Systematic variation associated with the toy fits.
    q2bin : Qsq
        $q^2$ bin for the analysis.
    project : Project
        Project identifier.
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
    path_gen= toy_dir.glob(f'{project}_{q2bin}_*.parquet')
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
