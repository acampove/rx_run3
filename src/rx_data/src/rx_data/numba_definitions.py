'''
Module holding functions meant to be used by ROOT through numba, in order to define new columns
'''
import ROOT

from typing import Final

_AREAS : Final[tuple[int, ...]] = (0, 1, 2)
'''Allowed areas'''

@ROOT.Numba.Declare(['int'] * 4, 'int')
def get_cat_ee(
    l1_hasbrem  : int,
    l2_hasbrem  : int,
    l1_brem_area: int,
    l2_brem_area: int) -> int:
    '''
    Parameters
    ------------------
    lx_hasbrem : If true, electron has brem
    lx_bremarea: Region in calorimeter where Brem photon fell

    Returns
    ------------------
    Category associated to candidate

`   -1: Invalid candidate
     0: None of the photons is in the Inner calorimeter
     1: One photon only is in the inner calorimeter
     2: Two photons are in the inner calorimeter
    '''
    if l1_brem_area not in _AREAS:
        return -1

    if l2_brem_area not in _AREAS:
        return -1

    if l1_hasbrem == 0 and l2_hasbrem == 0:
        return 0

    inner_1 = l1_hasbrem and l1_brem_area == 2
    inner_2 = l2_hasbrem and l2_brem_area == 2

    if inner_1 and not inner_2:
        return 1

    if inner_2 and not inner_1:
        return 1

    if inner_1 and inner_2:
        return 2

    return 0
