# tests/test_avl.py
from src.avl import AVLTree

def test_avl_insert_get():
    t = AVLTree()
    t.insert("b", {"load":10})
    t.insert("a", {"load":5})
    t.insert("c", {"load":15})
    assert t.get("a")["load"] == 5
    assert t.get("b")["load"] == 10
    assert t.get("c")["load"] == 15
    assert len(t.inorder()) == 3

# tests/test_avl.py
from src.avl import AVLTree

def test_avl_insert_get():
    t = AVLTree()
    t.insert("b", {"load":10})
    t.insert("a", {"load":5})
    t.insert("c", {"load":15})
    assert t.get("a")["load"] == 5
    assert t.get("b")["load"] == 10
    assert t.get("c")["load"] == 15
    assert len(t.inorder()) == 3
