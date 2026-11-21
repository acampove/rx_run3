'''
Module holding utilities used to make working with pydantic models easier
'''
import importlib.resources

from dmu import LogStore

log=LogStore.add_logger('dmu:generic:pydantic_utilities')
# ---------------------------------
def available_configs(
    package : str,
    fpath   : str = '.') -> list[str]:
    '''
    Parameters
    ---------------
    package: Name of the data package to scan
    fpath  : Subdirectory, WRT the package, where the config files live

    Returns
    ---------------
    List of config names, i.e. the file names with the `.yaml` extension removed
    '''
    pkg = importlib.resources.files(package)
    stems : list[str] = [
        path.name.removesuffix('.yaml')
        for path in pkg.joinpath(fpath).iterdir()
        if path.name.endswith('.yaml')]

    return sorted(stems)
