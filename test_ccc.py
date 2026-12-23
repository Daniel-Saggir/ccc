#!/usr/bin/env python3
"""Checks for ccc-app's plain logic. Run: python3 test_ccc.py"""
import importlib.machinery
import importlib.util
import os
import sys

sys.dont_write_bytecode = True
path = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'ccc-app')
loader = importlib.machinery.SourceFileLoader('ccc_app', path)
ccc = importlib.util.module_from_spec(importlib.util.spec_from_loader('ccc_app', loader))
loader.exec_module(ccc)


def test_neighbour():
    ids = ['a', 'b', 'c']
    assert [ccc.neighbour(ids, i, 1) for i in ids] == ['b', 'c', 'a']
    assert [ccc.neighbour(ids, i, -1) for i in ids] == ['c', 'a', 'b']
    for current in ('gone', None):  # filtered out or folded away, or no chat open
        assert ccc.neighbour(ids, current, 1) == 'a'
        assert ccc.neighbour(ids, current, -1) == 'c'
        assert ccc.neighbour([], current, 1) is None
    assert ccc.neighbour(['a'], 'a', 1) == ccc.neighbour(['a'], 'a', -1) == 'a'


if __name__ == '__main__':
    for name, test in list(globals().items()):
        if name.startswith('test_'):
            test()
            print('ok', name)
