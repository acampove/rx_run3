'''
Module with tests for Qsq enum
'''
import pytest

from pathlib   import Path
from rx_common import Qsq
# ----------------------
def test_bounds():
    '''
    Tests q2 bound retrieval
    '''
    for qsq in Qsq:
        # Every bin has a valid bound and lower < upper
        assert qsq.lower_bound <= qsq.upper_bound
        assert qsq.lower_bound >= 0.0
# ----------------------
def test_none_bounds():
    '''
    The none bin starts at zero
    '''
    assert Qsq.none.lower_bound == 0.0
# ----------------------
def test_is_rare():
    '''
    Tests the rare-mode classification
    '''
    assert all(q.is_rare for q in Qsq.rare)
    assert not Qsq.jpsi.is_rare
    assert not Qsq.psi2.is_rare
# ----------------------
def test_kind():
    '''
    Tests the rare/reso kind mapping
    '''
    assert all(q.kind == 'rare' for q in Qsq.rare)
    assert Qsq.jpsi.kind == 'reso'
    assert Qsq.psi2.kind == 'reso'
# ----------------------
def test_for_physics():
    '''
    Physics bins exclude the none bin
    '''
    assert Qsq.none not in Qsq.for_physics()
    assert Qsq.low    in Qsq.for_physics()
# ----------------------
def test_from_path():
    '''
    Tests q2 bin extraction from a path
    '''
    assert Qsq.from_path(Path('a/low/b.root'))    == Qsq.low
    assert Qsq.from_path(Path('a/jpsi/b.root'))   == Qsq.jpsi
    with pytest.raises(ValueError):
        Qsq.from_path(Path('a/no_bin_here/b.root'))
# ----------------------
def test_color():
    '''
    Tests the cached color property
    '''
    assert Qsq.low.color     == 'red'
    assert Qsq.central.color == 'blue'
    assert Qsq.jpsi.color    == 'black'
    assert Qsq.psi2.color    == 'orange'
    assert Qsq.high.color    == 'green'
    # cached, so repeated access returns the same value
    assert Qsq.low.color     == 'red'
    with pytest.raises(NotImplementedError):
        _ = Qsq.none.color
