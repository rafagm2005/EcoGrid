# src/avl.py
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Any

@dataclass
class AVLNode:
    key: Any
    value: Any
    height: int = 1
    left: Optional['AVLNode'] = None
    right: Optional['AVLNode'] = None

def height(node: Optional[AVLNode]) -> int:
    return node.height if node else 0

def update_height(node: AVLNode):
    node.height = 1 + max(height(node.left), height(node.right))

def balance_factor(node: AVLNode) -> int:
    return height(node.left) - height(node.right)

def rotate_right(y: AVLNode) -> AVLNode:
    x = y.left
    if x is None:
        return y
    T2 = x.right
    x.right = y
    y.left = T2
    update_height(y)
    update_height(x)
    return x

def rotate_left(x: AVLNode) -> AVLNode:
    y = x.right
    if y is None:
        return x
    T2 = y.left
    y.left = x
    x.right = T2
    update_height(x)
    update_height(y)
    return y

class AVLTree:
    def __init__(self):
        self.root: Optional[AVLNode] = None

    def insert(self, key, value):
        self.root = self._insert(self.root, key, value)

    def _insert(self, node: Optional[AVLNode], key, value) -> AVLNode:
        if not node:
            return AVLNode(key, value)
        if key < node.key:
            node.left = self._insert(node.left, key, value)
        elif key > node.key:
            node.right = self._insert(node.right, key, value)
        else:
            node.value = value
            return node

        update_height(node)
        bf = balance_factor(node)

        # LL
        if bf > 1 and key < node.left.key:
            return rotate_right(node)
        # RR
        if bf < -1 and key > node.right.key:
            return rotate_left(node)
        # LR
        if bf > 1 and key > node.left.key:
            node.left = rotate_left(node.left)
            return rotate_right(node)
        # RL
        if bf < -1 and key < node.right.key:
            node.right = rotate_right(node.right)
            return rotate_left(node)
        return node

    def get(self, key):
        node = self.root
        while node:
            if key == node.key:
                return node.value
            elif key < node.key:
                node = node.left
            else:
                node = node.right
        return None

    def inorder(self):
        res = []
        def _in(node):
            if not node: return
            _in(node.left)
            res.append((node.key, node.value))
            _in(node.right)
        _in(self.root)
        return res
