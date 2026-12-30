from app.services.draw import draw
import pytest

def test_draw():
    ids=draw([range(5),range(5,10)],3,76)
    assert len(ids)==len(set(ids))==6
    assert ids==draw([reversed(range(5)),range(5,10)],3,76)
    assert sum(i<5 for i in ids)==3
    with pytest.raises(ValueError):
        draw([[1,2]],3,5)
