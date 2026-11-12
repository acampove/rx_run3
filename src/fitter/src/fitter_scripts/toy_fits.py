
import os
import pandas as pnd

from pathlib   import Path
from rx_common import Project
from rx_common import Qsq
from fitter    import Systematic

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
    '''
    ana_dir = Path(os.environ['ANADIR'])
    toy_dir = ana_dir / f'systematics/{syst}'
    path_gen= toy_dir.glob(f'{project}_{q2bin}_*.parquet')
    paths   = list(path_gen)

    if not paths:
        raise ValueError(f'No paths found in: {toy_dir}')

    dfs = [ pnd.read_parquet(path) for path in paths ]

    return pnd.concat(dfs, ignore_index = True)
