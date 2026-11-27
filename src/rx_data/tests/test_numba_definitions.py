'''
Module containing tests for the functions defined in numba_definitions.py, which are
used by ROOT through numba in order to define new columns
'''
import pytest

from typing  import Final
from dmu     import LogStore
from rx_data import get_cat_ee

log=LogStore.add_logger('rx_data:test_numba_definitions')
# ----------------------------
_BREM_AREA_OUTER : Final[int] = 0
'''Calorimeter area corresponding to the outer ECAL region'''
_BREM_AREA_MIDDLE: Final[int] = 1
'''Calorimeter area corresponding to the middle ECAL region'''
_BREM_AREA_INNER : Final[int] = 2
'''Calorimeter area corresponding to the inner ECAL region, the one checked by the function'''
_BREM_AREA_INVALID: Final[int] = 3
'''Calorimeter area outside the allowed areas, invalid candidate'''

_CAT_INVALID  : Final[int] = -1
'''Category for candidates with a brem area outside the allowed areas'''
_CAT_NO_INNER : Final[int] = 0
'''Category for candidates where none of the brem photons is in the inner calorimeter'''
_CAT_ONE_INNER: Final[int] = 1
'''Category for candidates where one brem photon is in the inner calorimeter'''
_CAT_TWO_INNER: Final[int] = 2
'''Category for candidates where both brem photons are in the inner calorimeter'''

_CASES : Final[list[tuple[int, int, int, int, int]]] = [
    (0, 0, _BREM_AREA_INNER, _BREM_AREA_INNER, _CAT_NO_INNER),
    (1, 0, _BREM_AREA_INNER, _BREM_AREA_OUTER, _CAT_ONE_INNER),
    (0, 1, _BREM_AREA_INNER, _BREM_AREA_INNER, _CAT_ONE_INNER),
    (1, 1, _BREM_AREA_INNER, _BREM_AREA_INNER, _CAT_TWO_INNER),
    (1, 1, _BREM_AREA_INNER, _BREM_AREA_MIDDLE, _CAT_ONE_INNER),
    (1, 1, _BREM_AREA_MIDDLE, _BREM_AREA_OUTER, _CAT_NO_INNER),
    (1, 0, _BREM_AREA_MIDDLE, _BREM_AREA_OUTER, _CAT_NO_INNER),
    (0, 1, _BREM_AREA_OUTER, _BREM_AREA_MIDDLE, _CAT_NO_INNER),
    (1, 0, _BREM_AREA_INVALID, _BREM_AREA_OUTER, _CAT_INVALID),
    ]
'''Combinations of (hasbrem_1, hasbrem_2, area_1, area_2) with the expected category'''
# ----------------------------
@pytest.mark.parametrize(
    'hasbrem_1, hasbrem_2, area_1, area_2, category', _CASES)
def test_get_cat_ee(
    hasbrem_1: int,
    hasbrem_2: int,
    area_1   : int,
    area_2   : int,
    category : int) -> None:
    '''
    Tests the assignment of categories as a function of the brem flags and calorimeter areas

    Parameters
    -------------
    hasbrem_1: Whether the first electron has a brem photon
    hasbrem_2: Whether the second electron has a brem photon
    area_1   : Calorimeter area where the first brem photon fell
    area_2   : Calorimeter area where the second brem photon fell
    category : Category expected for the given combination of inputs
    '''
    log.debug(f'Testing: hasbrem=({hasbrem_1}, {hasbrem_2}), area=({area_1}, {area_2})')

    result : int = get_cat_ee(
        l1_hasbrem  = hasbrem_1,
        l2_hasbrem  = hasbrem_2,
        l1_brem_area= area_1,
        l2_brem_area= area_2)

    assert result == category
