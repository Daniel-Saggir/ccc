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


def test_now_unread():
    def after(old, *statuses, seen=False):
        """old's entry after these refreshes, written back the way Window.remember does."""
        for status in statuses:
            old = {'status': status, 'unread': ccc.now_unread(old, status, seen)}
        return old['unread']
    for active in ('busy', 'waiting'):
        assert after({}, active, 'idle')                                  # stopped while not on screen
        assert not after({}, active)                                      # still going
        assert not after({}, active, 'idle', seen=True)                   # on screen
        assert not after({'status': active, 'unread': True}, 'idle', seen=True)
        assert not after({}, active, 'idle', active)                      # started again
        assert after({}, active, 'idle', 'idle', 'idle')                  # stays unread over refreshes
        assert after({'status': active}, None)                            # stopped, and its file has no status
    assert not after({}, 'busy', 'waiting')
    assert after({}, 'busy', 'waiting', 'idle')
    assert not after({}, 'idle', 'idle')                                  # first launch
    assert not after({'cwd': '/x', 'slot': 'a', 'seen': 1, 'tabs': []}, 'idle')  # an entry from before unread existed
    assert not after({'status': None, 'unread': False}, 'idle')           # resumed after a reboot
    assert after({'status': None, 'unread': True}, 'idle')                # unread before the reboot


def chat(**kw):
    return {'pid': 1, 'sessionId': 'x' * 36, 'cwd': '/x', 'slot': 'ccc-app-1', 'pane': '%1', 'status': 'idle', **kw}


def test_lamp_of():
    bg, tmux, plain = dict(kind='bg', slot=None, pane=None), dict(slot=None), dict(slot=None, pane=None)
    for place in ({}, bg, tmux, plain):
        for unread in (False, True):
            assert ccc.lamp_of(chat(status='waiting', **place), unread) == 'waiting'
            assert ccc.lamp_of(chat(status='busy', **place), unread) == 'busy'
        assert ccc.lamp_of(chat(**place), True) == 'unread'
    assert [ccc.lamp_of(chat(**p)) for p in ({}, bg, tmux, plain)] == ['idle', 'bg', 'away', 'away']
    assert ccc.lamp_of(chat(status=None)) == 'idle'


def test_where():
    bg = dict(kind='bg', slot=None, pane=None)
    assert ccc.where(chat()) == 'Idle'
    assert ccc.where(chat(), unread=True) == 'Finished'
    assert ccc.where(chat(status='busy')) == 'Working'
    assert ccc.where(chat(status='waiting')) == 'Needs you'
    assert ccc.where(chat(status='waiting', waitingFor='permission prompt')) == 'Needs you · permission prompt'
    assert ccc.where(chat(waitingFor='left over')) == 'Idle'
    assert ccc.where(chat(status='waiting', waitingFor='permission prompt', **bg)) == 'Needs you · background · permission prompt'
    assert ccc.where(chat(status='busy', kind='bg')) == 'Working · background'  # opened in CCC: still a background chat
    assert ccc.where(chat(slot=None)) == 'Idle · in tmux, click to move here'
    assert ccc.where(chat(slot=None, pane=None)) == 'Idle · in a terminal'
    assert ccc.where(chat(status=None)) == 'Open'
    assert ccc.where(chat(status='shell')) == 'shell'  # a status this version doesn't know


def test_chat_in():
    a, b, c, away = chat(pid=1), chat(pid=2), chat(pid=3, slot='ccc-app-2'), chat(pid=4, slot=None)
    repos = [('/r', [away, a]), ('/s', [b, c])]
    assert ccc.chat_in(repos, 'ccc-app-1', 2) is b  # a split: two chats in one session
    assert ccc.chat_in(repos, 'ccc-app-1', 1) is a
    assert ccc.chat_in(repos, 'ccc-app-1') is a
    assert ccc.chat_in(repos, 'ccc-app-1', 3) is a  # that chat is in another session now
    assert ccc.chat_in(repos, 'ccc-app-2', 9) is c
    assert ccc.chat_in(repos, 'gone', 1) is None
    assert ccc.chat_in(repos, None) is None         # not the chats that have no session
    assert ccc.chat_in([], 'ccc-app-1', 1) is None


if __name__ == '__main__':
    for name, test in list(globals().items()):
        if name.startswith('test_'):
            test()
            print('ok', name)
