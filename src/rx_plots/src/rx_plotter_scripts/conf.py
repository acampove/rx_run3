'''
Configuration classes for the rx_plotter_scripts package
'''

from pydantic      import BaseModel
from dmu.generic   import Serializable
from dmu.plotting  import Config1D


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
