'''
Module with helper functions for fitter CLI
'''

import os
import pandas as pnd

from pathlib   import Path
from rx_common import Project
from rx_common import Qsq
from fitter    import Systematic

# -----------------------------------
def _df_from_path(path : Path, ijob : int) -> tuple[pnd.DataFrame, int]:
    '''Load toy fit parameter DataFrame from a parquet file and adjust toy indices.

    Parameters
    ----------
    path : Path
        Path to the parquet file.
    ijob : int
        Job index used to offset the toy indices.

    Returns
    -------
    pnd.DataFrame
        DataFrame with updated toy indices.
    '''
    df        = pnd.read_parquet(path)
    itoys     = df['Toy'].unique()
    offset    = itoys.size * (ijob + 1)
    df['Toy'] = df['Toy'] + offset

    return df, itoys.size
# -----------------------------------
def load_toys_df(syst : Systematic, q2bin : Qsq, project : Project) -> pnd.DataFrame:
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

    Returns
    -------
    pnd.DataFrame
        Concatenated DataFrame containing parameter information from all matching toy fit parquet files.

    Raises
    ------
    ValueError
        If no matching parquet files are found in the toy directory.

    ValueError
        On missing ANADIR environment variable
    '''
    ana_dir = Path(os.environ['ANADIR'])
    toy_dir = ana_dir / f'systematics/{syst}'
    path_gen= toy_dir.glob(f'{project}_{q2bin}_*.parquet')
    paths   = sorted(path_gen)

    if not paths:
        raise ValueError(f'No paths found in: {toy_dir}')

    ntoys_ref : int | None = None
    dfs : list[pnd.DataFrame] = []
    for ijob, path in enumerate(paths):
        df, these_toys = _df_from_path(path, ijob)
        dfs.append(df)

        if ntoys_ref is None:
            ntoys_ref = these_toys
        elif ntoys_ref != these_toys:
            raise ValueError(f'''Offset changed for {path}: {ntoys_ref} -> {these_toys}''')

    return pnd.concat(dfs, ignore_index = True)
