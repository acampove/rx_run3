'''
Configuration classes for the rx_plotter_scripts package
'''

from pydantic      import BaseModel
from dmu.generic   import Serializable
from dmu.plotting  import Config1D, Config2D


class CutflowConf(Serializable, BaseModel, frozen=True, strict=True, extra='allow'):
    '''
    Full configuration of a cutflow plot

    Holds the :class:`Config1D` plotting configuration under ``plt`` and the
    extra sections used to build the cutflow. ``extra='allow'`` is used to
    absorb the YAML anchor definitions (e.g. ``styling``, ``style``, ``cmb``,
    ``veto``) that sit at the top level of the config files
    '''
    plt : Config1D
    '''Plotting configuration, i.e. the body of the config file'''

    wp : dict[str, dict[str, list[float]]] = {}
    '''Mapping from working point name to the cmb/prc thresholds defining it'''

    mass_binning : dict[str, dict[str, float | int]] = {}
    '''Mapping from q2 bin to the binning overrides for the mass variables'''

    cutflow : dict[str, dict[str, str]] = {}
    '''Mapping from cutflow region to the cuts applied before the BDT'''
# --------------------------------------
class Plot2DScriptConf(Serializable, BaseModel, frozen=True, strict=True, extra='allow'):
    '''
    Full configuration of the 2D plotting script

    Holds the :class:`Config2D` plotting configuration under ``plt`` and the
    extra ``definitions`` and ``selection`` sections, which are used to prepare
    the dataframe but do not belong to the plotting configuration itself.
    ``extra='allow'`` is used to absorb the YAML anchor definitions that sit
    at the top level of the config files
    '''
    plt : Config2D
    '''Plotting configuration, i.e. the body of the config file'''

    definitions : dict[str, str] = {}
    '''Mapping from new column name to the expression defining it'''

    selection : dict[str, str] = {}
    '''Mapping from cut name to the expression used to filter the dataframe'''
