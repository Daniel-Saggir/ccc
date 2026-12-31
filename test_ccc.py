#!/usr/bin/env python3
"""Checks for ccc-app's plain logic. Run: python3 test_ccc.py"""
import importlib.machinery
import importlib.util
import os
import shlex
import subprocess
import sys
import tempfile
import types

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


def test_repo_choices():
    with tempfile.TemporaryDirectory() as d:
        for path in ('docs/b/.git', 'docs/A/.git', 'docs/plain', 'docs/tree', 'else/b', 'else/z'):
            os.makedirs(f'{d}/{path}')
        open(f'{d}/docs/tree/.git', 'w').close()  # a worktree: listed under its repo
        got = ccc.repo_choices({f'{d}/else/z'}, [f'{d}/else/b', f'{d}/gone', f'{d}/docs/A'], f'{d}/docs')
        assert got == [(f'{d}/else/z', 'z'), (f'{d}/docs/A', 'A'), (f'{d}/docs/b', f'{d}/docs/b'), (f'{d}/else/b', f'{d}/else/b')]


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


def rows(repos, trees={}, finished=(), folded=(), **kw):
    """layout()'s rows, short: a chat as 'name under', a head as 'kind folder extra'."""
    ccc._mains.update({root: '/r' if root.startswith('/r') else root for root, _ in repos})
    out = []
    for kind, what, *more in ccc.layout(repos, trees, set(finished), set(folded), **kw):
        out.append(f"{what['name']} {more[1]}" if kind == 'chat' else ' '.join([kind, os.path.basename(what), *map(str, more)]))
    return out


def test_layout():
    idle, busy, wait = chat(name='idle'), chat(name='busy', status='busy'), chat(name='wait', status='waiting', startedAt=1)
    assert rows([]) == []
    # a repo's own chat, a worktree with one chat, one with two of which one waits, and one without
    repos = [('/r/one', [busy]), ('/r/two', [chat(name='b', startedAt=2), wait]), ('/r', [idle])]
    trees = {'/r': [('/r/one', 'one'), ('/r/two', 'x/two'), ('/r/none', '')]}
    whole = ['repo r 4', 'tree r 1', 'idle tree', 'tree one 1', 'busy tree', 'tree two 2', 'wait tree', 'b tree', 'bare none']
    assert rows(repos, trees) == whole                                           # master first; the first started first
    for status in ('busy', 'waiting', 'idle'):                                   # no status moves a chat
        assert rows([(root, [{**s, 'status': status, 'statusUpdatedAt': 9} for s in ss]) for root, ss in repos], trees) == whole
    assert rows(repos, trees, ['/r/one']) == whole                               # nor does a merged PR
    assert rows(repos[:2], trees) == ['repo r 3', 'bare r', *whole[3:]]          # master without a chat is first too
    assert rows(repos, trees, folded=['/r']) == whole[:1]
    assert rows(repos, trees, folded=['/r/two']) == [r for r in whole if r not in ('wait tree', 'b tree')]
    assert rows(repos, trees, folded=['main:/r', '/gone']) == [r for r in whole if r != 'idle tree']  # the main checkout alone, not its repo
    assert rows([('/r', [idle])]) == ['repo r 1', 'idle repo']                   # a plain folder has no worktrees
    # a repo without any chat stays, with its worktrees; a filter leaves it out
    assert rows([], trees) == ['repo r 0', 'bare r', 'bare none', 'bare one', 'bare two']
    assert rows([], trees, folded=['/r']) == ['repo r 0'] and rows([], trees, show='idle') == rows([], trees, text='zzz') == []
    # the filter chips leave out the worktrees without a chat
    assert rows(repos, trees, show='waiting') == ['repo r 1', 'tree two 1', 'wait tree']
    assert rows(repos, trees, show='busy') == ['repo r 1', 'tree one 1', 'busy tree']
    # a search: chats by name, repo, folder; worktrees by folder and branch
    assert rows(repos, trees, text='ONE') == ['repo r 1', 'tree one 1', 'busy tree', 'bare none']
    assert rows([('/r', [idle])], trees, text='x/two') == ['repo r 0', 'bare two']
    assert rows(repos, trees, text='zzz') == []
    # merged worktrees: only those without a chat, also when that chat is filtered out; they start folded
    merged = {'/r': [('/r/one', ''), ('/r/m1', ''), ('/r/m2', '')]}
    assert rows([('/r/one', [wait])], merged, ['/r/one', '/r/m1', '/r/m2']) == ['repo r 1', 'bare r', 'tree one 1', 'wait tree', "merged r ['/r/m1', '/r/m2']"]
    assert rows([('/r/one', [idle])], merged, ['/r/one', '/r/m1'], ['merged:/r'])[-3:] == ['bare m2', "merged r ['/r/m1']", 'bare m1']
    assert rows([('/r/one', [idle])], merged, ['/r/one', '/r/m1'], text='m1') == ['repo r 0', "merged r ['/r/m1']", 'bare m1']
    # repos go by name
    assert rows([('/b', [wait]), ('/a', [idle])]) == ['repo a 1', 'idle repo', 'repo b 1', 'wait repo']


def test_moved():
    names = ['a', 'b', 'c']
    assert ccc.moved([], names, 'a', 'c') == ['b', 'c', 'a'] and ccc.moved([], names, 'c', 'a') == ['c', 'a', 'b']
    assert ccc.moved([], names, 'a', 'b') == ['b', 'a', 'c'] == ccc.moved([], names, 'b', 'a')
    assert ccc.moved(['gone', 'c', 'x'], ['c', 'a', 'b'], 'b', 'c') == ['gone', 'b', 'c', 'x', 'a']
    # only among its own kind, under the same head; master stays first
    can = ccc.can_drop
    assert can(('r',), ('s',)) and can(('r', 'a'), ('r', 'b')) and can(('r', 'a', '1'), ('r', 'a', '2')) and can(('r', 'r', '1'), ('r', 'r', '2'))
    for path, target in ((('r',), ('r',)), (('r', 'a'), ('s', 'b')), (('r', 'a'), ('r', 'r')), (('r', 'r'), ('r', 'a')),
                         (('r', 'a', '1'), ('r', 'b', '2')), (('r', 'a', '1'), ('r', 'a')), (('r', 'a'), ('s',))):
        assert not can(path, target)
    repos = [('/r', [chat(name='m')]), ('/r/one', [chat(name='x', sessionId='x'), chat(name='y', sessionId='y')]), ('/s', [chat(name='s')])]
    trees = {'/r': [('/r/one', ''), ('/r/none', '')]}
    assert rows(repos, trees, order=['/s', '/r/none', 'y', '/r']) == [
        'repo s 1', 's repo', 'repo r 3', 'tree r 1', 'm tree', 'bare none', 'tree one 2', 'y tree', 'x tree']


def test_shown():
    s = chat(name='x')
    ccc._mains['/r/one'] = '/r'
    ccc._names['/r/one'] = 'Billing'
    try:
        assert ccc.shown('/r/one') == 'Billing' and ccc.shown('/r') == 'r' and ccc.shown('/') == '/'
        assert ccc.matches('/r/one', s, 'bill') and not ccc.matches('/r', s, 'bill')  # found by the name it is shown by
    finally:
        ccc._names.clear()


def test_chip_counts():
    repos = [('/r', [chat(name='a', status='waiting'), chat(name='b', status='busy')]), ('/s', [chat(name='c', status=None), chat(name='d', status='shell')])]
    assert ccc.chip_counts(repos) == {'all': 4, 'waiting': 1, 'busy': 1, 'idle': 2}
    assert ccc.chip_counts(repos, 'B') == {'all': 1, 'waiting': 0, 'busy': 1, 'idle': 0}
    assert ccc.chip_counts([]) == {'all': 0, 'waiting': 0, 'busy': 0, 'idle': 0}


def test_age_text():
    now = 1_000_000
    ages = [ccc.age_text((now - s) * 1000, now) for s in (0, 59, 60, 3599, 3600, 86399, 86400, 9 * 86400, -30)]
    assert ages == ['now', 'now', '1m', '59m', '1h', '23h', '1d', '9d', 'now']  # the last: a clock that is a bit ahead
    assert ccc.age_text(None, now) == ccc.age_text(0, now) == ''


def test_stage_text():
    assert [ccc.stage_text(s) for s in ('local', 'review', 'prod')] == [('local', 'Local'), ('review', 'Review'), ('prod', 'Prod')]
    assert ccc.stage_text('qa0') == ('qa', 'QA 0') and ccc.stage_text('qa11') == ('qa', 'QA 11')
    assert ccc.stage_text(None) is ccc.stage_text('') is ccc.stage_text('unknown') is None


def test_next_counts():
    now, idle, busy = 1000, (5, False), (5, True)
    assert ccc.next_counts({}, {}, now) == []
    assert ccc.next_counts({'a': idle, 'b': idle, 'c': idle}, {}, now) == ['a', 'b']                 # two at most
    assert ccc.next_counts({'a': idle, 'b': busy}, {'a': (now - 59, 5, 1), 'b': (now - 14, 5, 1)}, now) == []
    assert ccc.next_counts({'a': idle, 'b': busy}, {'a': (now - 60, 5, 1), 'b': (now - 15, 5, 1)}, now) == ['a', 'b']
    counts = {'old': (now - 900, 5, 1), 'older': (now - 990, 5, 1), 'changed': (now - 1, 4, 1)}
    assert ccc.next_counts({'old': idle, 'older': idle, 'changed': idle}, counts, now) == ['changed', 'older']
    assert ccc.next_counts({'old': idle, 'changed': idle, 'new': idle}, counts, now) == ['new', 'changed']


def test_ci_chip():
    def pr(state='OPEN', checks=None):
        return {'state': state, 'draft': False, 'url': '', 'checks': checks}
    assert ccc.ci_chip(None) is ccc.ci_chip(pr()) is ccc.ci_chip(pr(checks='running')) is None
    assert ccc.ci_chip(pr(checks='failing')) == ('CI ✗', 'error')
    assert ccc.ci_chip(pr(checks='passing')) == ('CI ✓', 'success')
    assert ccc.ci_chip(pr('MERGED', 'failing')) == ('merged', 'success')
    assert ccc.ci_chip(pr('CLOSED', 'passing'))[0] == 'closed'


def test_by_service():
    def paths(*names):
        return [(name, [f['path'] for f in files]) for name, files in ccc.by_service([{'path': p} for p in names])]
    assert paths('doc-api/a.ts', 'README.md', 'doc-api/x/b.ts', 'api/c.ts', 'doc-api/new.ts') == [  # untracked files come last from git
        ('api', ['api/c.ts']), ('doc-api', ['doc-api/a.ts', 'doc-api/x/b.ts', 'doc-api/new.ts']), ('', ['README.md'])]
    assert paths() == []


def test_code_colors():
    """Every colored piece must be the right text at the right place: the offsets go straight into the text view."""
    if not ccc.pygments:
        return
    lines = ['@@ -1,4 +1,5 @@ x', ' /* old', '-gone */ const a = 1;', '+still', '+*/ const total = await getAll("x é👍");', ' // end', '@@ -9 +9 @@', '+return Foo;']
    got = {(i, lines[i][a:b]): color for i, a, b, color in ccc.code_colors('api/a.tsx', lines)}
    blue, purple, green, text, call = '#569cd6', '#c586c0', '#6a9955', '#ce9178', '#dcdcaa'
    assert got[1, '/* old'] == got[2, 'gone */'] == got[3, 'still'] == got[4, '*/'] == got[5, '// end'] == green, got
    assert got[2, 'const'] == got[4, 'const'] == blue and got[4, 'await'] == got[7, 'return'] == purple
    assert got[4, 'getAll'] == call and got[4, 'total'] == '#9cdcfe' and got[7, 'Foo'] == '#4ec9b0'
    assert any(i == 4 and 'x é👍' in piece and color == text for (i, piece), color in got.items())
    assert ccc.code_colors('no.suchkind', lines) == ccc.code_colors('a.ts', []) == []


def test_notes():
    lines = ['@@ -10,4 +20,5 @@ def f():', ' a', '-old', '+new', '+x', ' b', '\\ No newline at end of file', '@@ -50 +61,2 @@', ' z', '+x']
    assert [ccc.line_number(lines, i) for i in (1, 2, 3, 4, 5, 8, 9)] == [20, 11, 21, 22, 23, 61, 62]  # a removed line: its old number
    assert ccc.line_number(['+a', '+b'], 1) == 2  # an untracked file has no hunks

    def note(line, at, text='why?'):
        return {'file': 'src/a.py', 'line': line, 'at': at, 'text': text}
    assert ccc.place_note(note('+x', 4), lines) == 4
    assert ccc.place_note(note('+x', 8), lines) == 9  # the same text twice: the nearest
    assert ccc.place_note(note('+gone', 4), lines) is ccc.place_note(note('+x', 0), []) is None
    assert ccc.notes_message([note('-old', 2), note('+gone', 4, 'two')], [{'path': 'src/a.py', 'lines': lines}]) == (
        'Review notes:\n  src/a.py:11, removed line "old"\n    why?\n  src/a.py, "gone"\n    two')
    assert ccc.quoted('+' + 'y' * 300) == '"' + 'y' * 200 + '…"'
    assert ccc.clean('a\tb\r\x1b[201~c\x03\x9b\nd é') == 'a   b[201~c\nd é'  # nothing can end the paste or press a key


def test_notes_of_the_shown_chat():
    a, b = {'sessionId': 'a'}, {'sessionId': 'b'}
    one, two = {'sid': 'a'}, {'sid': 'b'}
    win = types.SimpleNamespace(act=b, changed=a, editing=None, state={'notes': {'a': [one], 'b': [two]}})
    assert ccc.Window.notes(win) == [one]  # b was just opened, but the changes shown are still a's
    win.editing = {'sid': 'b'}
    assert ccc.Window.notes(win) == [one]
    win.editing = {'sid': 'a', 'text': ''}
    assert ccc.Window.notes(win) == [one, win.editing]
    win.changed = None
    assert ccc.Window.notes(win) == []


def test_has_draft():
    """Input boxes as Claude Code 2.1.357 draws them."""
    def box(*lines, mark='\x1b[39m❯'):
        return '\n'.join(['● Done', '\x1b[38;5;244m' + '─' * 20 + ' my-chat ─', mark + '\xa0' + '\n'.join(lines),
                          '\x1b[38;5;244m' + '─' * 31, '\x1b[39m  ⏸ manual mode on'])
    grey = '\x1b[2mTry "how does <filepath> work?"\x1b[0m'
    queued = '\x1b[2mPress up to edit queued messages\x1b[0m'
    assert not ccc.has_draft(box('')) and not ccc.has_draft(box(grey)) and not ccc.has_draft(box(queued))
    assert ccc.has_draft(box('a draft')) and ccc.has_draft(box('two', '  lines')) and ccc.has_draft(box('[Pasted text #1 +39 lines]'))
    assert ccc.has_draft(box(grey, mark='\x1b[38;5;211m!'))  # shell mode: the text would be run
    assert ccc.has_draft('') and ccc.has_draft(' Do you want to proceed?\n ❯ 1. Yes\n   2. No\n' + '─' * 31)  # not sure = yes


def test_branch_may_go():
    merged, other = {'state': 'MERGED', 'head': 'abc'}, {'state': 'OPEN', 'head': 'abc'}
    assert ccc.branch_may_go('abc', None, 'refs/remotes/origin/main')       # pushed, or merged without squashing
    assert ccc.branch_may_go('abc', merged, '')                             # squash-merged: no remote branch has it
    assert not ccc.branch_may_go('abd', merged, '')                         # a commit after the merge
    assert not ccc.branch_may_go('abc', other, '')
    assert not ccc.branch_may_go('abc', None, '')
    assert not ccc.branch_may_go('', merged, 'refs/remotes/origin/main')    # no such branch


def test_older_pr():
    with tempfile.TemporaryDirectory() as d:
        def git(*args, at=1000):
            env = {**os.environ, 'GIT_COMMITTER_DATE': f'@{at} +0000'}
            return subprocess.run(['git', '-c', 'user.name=T', '-c', 'user.email=t@example.invalid', '-C', d, *args], check=True,
                                  capture_output=True, text=True, env=env).stdout.strip()
        git('init', '-q', '-b', 'main')
        git('commit', '-q', '--allow-empty', '-m', 'one')
        git('branch', 'work', at=2000)
        head = git('rev-parse', 'work')
        assert ccc.older_pr(d, 'work', 1500, 'other')           # merged before this branch was made
        assert not ccc.older_pr(d, 'work', 2500, 'other')       # merged since
        assert not ccc.older_pr(d, 'work', 1500, head)          # the merged branch, checked out again
        git('checkout', '-q', 'work')
        git('commit', '-q', '--allow-empty', '-m', 'two', at=3000)
        assert ccc.older_pr(d, 'work', 1500, 'other') and not ccc.older_pr(d, 'work', 2500, 'other')
        git('reflog', 'delete', 'work@{1}')                     # when it was made isn't known any more
        assert not ccc.older_pr(d, 'work', 1500, 'other')


def test_deleting_keeps_commits():
    """keep_worktree and drop_branch on a real repo."""
    load, tmux = ccc.load, ccc.tmux
    with tempfile.TemporaryDirectory() as d:
        def git(*args):
            return subprocess.run(['git', '-c', 'user.name=T', '-c', 'user.email=t@example.invalid', '-C', d, *args], check=True,
                                  capture_output=True, text=True).stdout.strip()
        try:
            ccc.load, ccc.tmux = lambda: [], lambda *_: ''  # no chats: this test must not depend on the ones running here
            git('init', '-q', '-b', 'main')
            git('commit', '-q', '--allow-empty', '-m', 'one')
            git('update-ref', 'refs/remotes/origin/main', 'HEAD')
            tree = os.path.join(d, 'tree')
            git('worktree', 'add', '-q', '-b', 'work', tree)
            assert ccc.keep_worktree(tree, 'work', []) == ''
            assert 'on branch work now' in ccc.keep_worktree(tree, 'old', [])
            with open(os.path.join(tree, 'new'), 'w'):
                files, error = ccc.uncommitted(tree)
                assert (files, error) == ('?? new\n', '')
                assert ccc.keep_worktree(tree, 'work', []) == ccc.keep_worktree(tree, 'work', [], '?? other\n') == ccc.DIRTY
                assert ccc.keep_worktree(tree, 'work', [], files) == ''     # the second question showed exactly these
            ccc.load = lambda: [(tree, [chat(name='late', cwd=tree)])]
            assert 'late' in ccc.keep_worktree(tree, 'work', [])
            assert 'late' not in ccc.keep_worktree(tree, 'work', [chat()])  # the confirmation counted it
            ccc.load = lambda: []
            ccc.tmux = lambda *_: f'{ccc.PREFIX}1\t{tree}'
            assert 'starting' in ccc.keep_worktree(tree, 'work', [])
            assert 'starting' not in ccc.keep_worktree(tree, 'work', [chat(slot=f'{ccc.PREFIX}1')])
            ccc.tmux = lambda *_: f'{ccc.PREFIX}1\t{tree}-2'                 # another folder whose name starts the same
            assert 'starting' not in ccc.keep_worktree(tree, 'work', [])
            git('worktree', 'remove', '--force', tree)
            assert ccc.keep_worktree(tree, 'work', []) == ''                # gone already

            assert ccc.drop_branch(d, 'work', None) == '' and git('branch', '--list', 'work') == ''        # pushed
            git('checkout', '-q', '-b', 'more')
            git('commit', '-q', '--allow-empty', '-m', 'two')
            head = git('rev-parse', 'HEAD')
            git('checkout', '-q', 'main')
            assert "aren't pushed" in ccc.drop_branch(d, 'more', None) and git('branch', '--list', 'more')
            assert ccc.drop_branch(d, 'more', {'state': 'MERGED', 'head': head}) == '' and not git('branch', '--list', 'more')
            assert ccc.drop_branch(d, 'more', None) == ''                   # gone already
        finally:
            ccc.load, ccc.tmux = load, tmux


def test_git_error():
    def error(stderr):
        return ccc.git_error(subprocess.CompletedProcess([], 1, '', stderr), 'git failed')
    assert error("Preparing worktree\nfatal: 'main' is already checked out\n") == "'main' is already checked out"
    assert error("fatal: no such branch\nhint: try this\nhint: or that\n") == 'no such branch'
    assert error('') == error('hint: only hints\n') == 'git failed'


RULE, NAMED = '─' * 40, '─' * 28 + ' my-chat ─'


def asks(*lines, hint=' tab to amend · esc to cancel', above=('● Bash(ls)', '')):
    """A screen with a question, as Claude Code 2.1.357 draws it."""
    return '\n'.join([*above, RULE, *lines, '', hint, NAMED])


COMMAND = (' Bash command', ' List the files', '', '╌' * 40, ' ls -a', '╌' * 40, '', ' Do you want to proceed?')
YES_NO = (' ❯ 1. Yes', '   2. Yes, and switch to auto mode · auto mode handles these prompts for you', '   3. No')


def test_question():
    q = ccc.question(asks(*COMMAND, *YES_NO))
    assert q['options'] == [('1', 'Yes'), ('3', 'No')] and q['more']  # nothing that allows more than this once
    assert q['text'] == 'Bash command\nList the files\nls -a\nDo you want to proceed?'
    assert ccc.question(asks(*COMMAND, *YES_NO)) == q != ccc.question(asks(*COMMAND, *YES_NO).replace('ls -a', 'ls -A'))
    colours = ('  Ask · Colour', '', '  Which colour do you like?', '  ❯ 1. Red', '       warm', '    2. Blue', '       cold', '    3. Type something else')
    choose = '  ↑/↓ to navigate · enter to select · esc to cancel'
    assert ccc.question(asks(*colours, hint=choose))['options'] == [('1', 'Red\nwarm'), ('2', 'Blue\ncold')]
    plan = ("   Here is Claude's plan:", '', '   - Do it', '', '   Would you like to proceed?', '', '   ❯ 1. Yes, and use auto mode', '     2. Yes, manually approve edits',
            '     3. Tell Claude what to change', '        shift+tab to approve with this feedback')
    assert ccc.question(asks(*plan, hint='   ctrl+g to edit in VS Code · ~/.claude/plans/a-b.md · esc to cancel'))['options'] == [('2', 'Yes, manually approve edits')]

    def none(*lines, **kw):
        assert ccc.question(asks(*lines, **kw)) is None, lines
    assert ccc.question(asks(*COMMAND, *YES_NO), typing=True) is None  # a digit would be typed
    none('  Ask · Toppings', '', '  Which?', '  ❯ 1. [ ] Cheese', '    2. [✔] Olives', '       Submit', hint='  ↑/↓ to navigate · space to toggle · esc to cancel')
    none('  Ask · Toppings', '', '  Which?', '  ❯ 1. [ ] Cheese', '    2. [✔] Olives', hint=choose)
    none('  Ask  Size ✔   Shape   Submit', '', '  Which shape?', '  ❯ 1. Round', '    2. Square', hint=choose)  # several parts
    none('  Ask  Size ✔   Shape ✔   Submit', '', '  Size:   Small', '', '  ❯ 1. Submit answers', '    2. Cancel', hint=choose)
    none(*COMMAND, *YES_NO, hint=' ↑ 37 more lines\n tab to amend · esc to cancel')  # the top is cut off
    none(*COMMAND[:5], *[' ls'] * 20, *COMMAND[5:], *YES_NO)  # too long for a card
    none(*COMMAND, *YES_NO, hint=' press a key')
    none(*COMMAND, '   1. Yes', '   2. No')  # no cursor
    none(*COMMAND, ' ❯ 2. Yes', '   3. No')  # the first is missing
    none(' Trust this folder?', '', ' /a/b', '', ' ❯ No, exit', '   Yes, I trust this folder', hint=' enter to confirm · esc to cancel')
    assert ccc.question('') is ccc.question('● Done\n' + NAMED + '\n❯\xa0\n' + RULE + '\n  ⏸ manual mode on') is None
    fake = (' ls', ' Do you want to proceed?', ' ❯ 1. Yes', '   2. No', '', ' tab to amend · esc to cancel')  # a command that looks like a question
    assert ccc.question(asks(*COMMAND[:4], *fake, *COMMAND[5:], *YES_NO))['options'] == [('1', 'Yes'), ('3', 'No')]


def test_one_click():
    for option in ('Yes', 'No', 'No, and tell Claude what to do differently', 'Yes, manually approve edits', 'Red\nwarm'):
        assert ccc.one_click(option), option
    for option in ("Yes, and don't ask again for example.com", 'Yes, and switch to accept edits (auto-approve file edits) for this session (shift+tab)',
                   'Yes, and use auto mode', 'Yes, and\nswitch to auto mode', 'Yes, and something new', 'Type something else', 'Tell Claude what to change\nshift+tab to approve'):
        assert not ccc.one_click(option), option


def test_last_output():
    box = '\n'.join([NAMED, '❯\xa0Try "fix lint errors"', RULE, '  5h 38% | Sonnet', '  ⏸ manual mode on'])
    assert ccc.last_output('● Write(a.txt)\n  ⎿  Wrote 1 line\n\n● Created a.txt\n\n✻ Cogitated for 2s\n\n' + box, False) == (
        'Created a.txt')
    assert ccc.last_output('✽ Galloping…\n  ⎿  Tip: Run /doctor\n\n' + box, False) == '✽ Galloping…'
    said = """● Bash(ls)
  ⎿  a.txt
     b.txt

● The draft PR is open.
  - PROD: there is no migration. Everyone gets a 401 until you add a
    pharmacy's key.

  I haven't checked
  the CI run.

✻ Churned for 8m 22s · done 2:02 PM
                                        new task? /clear to save 275.3k tokens
∷ This conversation is also open in another terminal ("x",
  ~/x, idle for 2h)

"""
    assert ccc.last_output(said + box, False) == ("The draft PR is open.\n- PROD: there is no migration. Everyone gets a 401 until you add a "
                                                  "pharmacy's key.\nI haven't checked the CI run.")
    assert ccc.last_output('● Read it.\n\n  ⎿  Loaded\n     x/CLAUDE.md\n\n' + box, False) == 'Read it.'
    assert ccc.last_output('● Done.\n\n❯ and now\n  the tests\n\n' + box, False) == 'You: and now the tests'
    assert ccc.last_output(asks(*COMMAND, *YES_NO), True).startswith('Bash command\nList the files\nls -a')
    assert ccc.last_output('', False) == ccc.last_output('', True) == ''


def test_can_open():
    assert ccc.can_open(chat())
    assert ccc.can_open(chat(slot=None))                                    # in another tmux session: can be moved here
    assert ccc.can_open(chat(slot=None, pane=None, kind='bg'))
    assert not ccc.can_open(chat(slot=None, pane=None))                     # in a plain terminal


def test_claude_args():
    messages = ("it's", '"x"', '$HOME `id` $(id)', 'a; b;', ';', '-x', '--', 'one\ntwo\n', '\ttab', 'end\\', '/clear', '*', '~', '👍', '  x  ')
    for text in messages:
        assert shlex.split(ccc.claude_args('n', text)) == ['--name', 'n', '--', text]
        assert not ccc.claude_args('n', text).endswith(';')                 # tmux would take it as its own
        shown = subprocess.run(['sh', '-c', f'printf "%s\\0" {ccc.claude_args(text, text)}'], capture_output=True, text=True, cwd='/').stdout
        assert shown.split('\0')[:-1] == ['--name', text, '--', text]
    assert ccc.claude_args() == ccc.claude_args('', ' \n\t') == ''
    assert ccc.claude_args('a b') == "--name 'a b'"
    assert ccc.copy_args('1-2') == '--resume 1-2 --fork-session'
    assert shlex.split(ccc.copy_args('1-2', "it's")) == ['--resume', '1-2', '--fork-session', '--name', "it's"]
    assert ccc.claude_args(message='hi') == '-- hi'


def test_bytes_over():
    assert ccc.bytes_over('/x', 'claude') == 0
    room = 16364 - sum(len(os.fsencode(arg)) + 1 for arg in ccc.slot_args(ccc.PREFIX + 'xxxxxx', '/x', ''))
    assert ccc.bytes_over('/x', 'x' * room) == 0 and ccc.bytes_over('/x', 'x' * (room + 1)) == 1  # tried with tmux 3.6: this is its limit
    over = ccc.bytes_over('/x', 'x' * 20000)
    assert ccc.bytes_over('/xyz', 'x' * 20000) == over + 2                  # the folder counts too
    assert ccc.bytes_over('/x', 'é' * 10000) == over                        # bytes, not characters



def test_shared_in():
    import json
    with tempfile.TemporaryDirectory() as d:
        def put(path, text=''):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'a') as f:
                f.write(text)
        for name in ('src/a.js', 'my notes.md', 'b.py'):
            put(f'{d}/{name}')
        a, notes, b = (f'{d}/{name}' for name in ('src/a.js', 'my notes.md', 'b.py'))
        names = lambda text: [what for what, _ in ccc.named_in(text, d)]
        assert names('see https://x.io/a_(b)?q=1, and (https://y.io/z). **https://z.io** [w](https://w.io)') == [
            'https://x.io/a_(b)?q=1', 'https://y.io/z', 'https://z.io', 'https://w.io']
        assert names(f'`my notes.md`, src/a.js:12, [b](b.py), @src/a.js and {b}.') == [notes, a, b, a, b]
        assert names('b.py, gone/x.js, and/or, `ls -a`, https://x.io/src/a.js') == ['https://x.io/src/a.js']  # a bare word isn't a path
        kibana = "https://k.io/app#/d?_g=(time:(from:now-1d,to:now))&_a=(query:'a')"
        assert names(f'{kibana}.') == [kibana]
        home, ccc.HOME = ccc.HOME, d
        log = f'{d}/.claude/projects/p/sid.jsonl'
        say = lambda kind, content, **more: json.dumps({'type': kind, 'message': {'content': content}, 'cwd': d, 'timestamp': 't', **more},
                                                       separators=(',', ':')) + '\n'
        try:
            put(log, say('user', 'look at https://one.io <system-reminder>https://no.io</system-reminder>') + say('assistant', [{'type': 'text', 'text': '`b.py`'}])
                + say('user', [{'type': 'tool_result', 'content': 'https://no.io'}]) + say('user', 'https://no.io', isMeta=True)
                + say('assistant', [{'type': 'tool_use', 'input': {'x': 'https://no.io'}}]))
            assert list(ccc.shared_in('sid')) == ['https://one.io', b] and ccc.shared_in('sid')[b][0] == 'Claude'
            more = say('assistant', [{'type': 'text', 'text': 'https://one.io again'}])
            put(log, more[:30])                                         # caught mid-write
            assert list(ccc.shared_in('sid')) == ['https://one.io', b]
            put(log, more[30:])
            assert list(ccc.shared_in('sid')) == [b, 'https://one.io']  # named last, listed last
            assert ccc.shared_in('none') == {}
        finally:
            ccc.HOME = home


def test_github_slug():
    for url in ('git@github.com:o/r.git', 'https://github.com/o/r', 'https://github.com/o/r.git\n', 'ssh://git@github.com/o/r.git'):
        assert ccc.github_slug(url) == 'o/r', url
    for url in ('', 'https://gitlab.com/o/r', 'https://notgithub.com/o/r', '/home/me/github.com', 'https://github.com/o'):
        assert ccc.github_slug(url) == '', url


def test_cloud_chat():
    import json

    def say(text, mine=True, **report):
        marker = f'\n<!-- ccc {json.dumps(report)} -->' if report else ''
        return {'viewerDidAuthor': mine, 'createdAt': '2026-01-01T00:01:00Z', 'body': text + marker}

    def chat(*comments, told=None, after=60):
        return ccc.cloud_chat({'url': 'u', 'number': 1, 'title': 't', 'createdAt': '2026-01-01T00:00:00Z', 'comments': comments}, told, 1767225600 + after)
    assert chat()['state'] == 'busy' and chat(after=700)['state'] == 'waiting'          # nothing picked it up
    start = say('On it', state='working', session='session_a1', branch='', options=[])
    ask = say('Which {one}?', state='asks', branch='claude/1-x', options=['A {b}', 'B', 3, ''])
    got = chat(start, say('a plain comment'), ask)
    assert (got['state'], got['text'], got['options']) == ('waiting', 'Which {one}?', ['A {b}', 'B'])
    assert (got['session'], got['branch']) == ('session_a1', 'claude/1-x')                # the last one that is known
    assert chat(start, ask, told=2)['state'] == 'busy' and not chat(start, ask, told=2)['options']  # you answered
    assert chat(start, ask, say('Done', state='done'), told=2)['state'] == 'done'
    signed = say('Done', state='done')
    signed['body'] += '\n\n---\n_Generated by [Claude Code](https://claude.ai/code)_'
    assert chat(start, signed)['text'] == 'Done'
    evil = say('x', mine=False, state='done', session='session_evil', branch='evil')     # anyone can comment on a public repo
    assert chat(start, evil) == chat(start)
    for bad in ({'session': '--help'}, {'session': 7}, {'branch': '-x'}, {'branch': 'a b'}):
        got = chat(say('x', state='done', **bad))
        assert got['session'] == got['branch'] == ''
    broken = {**start, 'body': 'x\n<!-- ccc {"state": -->\n<!-- ccc {oops} -->'}
    assert chat(start, broken) == chat(start)
    with open(os.path.join(os.path.dirname(path), 'cloud-setup.md')) as f:              # what the worker is told to write
        markers = ccc.REPORT.findall(f.read())
    assert len(markers) == 1 and set(json.loads(markers[0])) == {'state', 'session', 'branch', 'options'}


def test_tell_cloud():
    with tempfile.TemporaryDirectory() as d:
        def claude(script):
            with open(f'{d}/claude', 'w') as f:
                f.write('#!/bin/sh\n' + script)
            os.chmod(f'{d}/claude', 0o755)
            return ccc.tell_cloud(d, 'session_a', '-x')
        before = os.environ['PATH']
        os.environ['PATH'] = f'{d}:{before}'
        try:
            assert claude('echo \'{"ok": true}\'') == ''
            assert claude('echo \'{"ok": false, "error": "gone"}\'') == 'gone'
            assert claude('echo boom >&2; exit 1') == 'boom'
            assert claude('echo hello') and claude('true')                              # not confirmed: not sent
        finally:
            os.environ['PATH'] = before


def test_cloud_ready():
    with tempfile.TemporaryDirectory() as d:
        def ready(view, label):
            with open(f'{d}/gh', 'w') as f:
                f.write(f'#!/bin/sh\nif [ $1 = repo ]; then {view}; else {label}; fi')
            os.chmod(f'{d}/gh', 0o755)
            return ccc.cloud_ready(d)
        subprocess.run(['git', '-C', d, 'init', '-q'], check=True)
        before = os.environ['PATH']
        os.environ['PATH'] = f'{d}:{before}'
        missing = 'echo "gh: Not Found (HTTP 404)" >&2; exit 1'
        try:
            assert ready('echo PUBLIC', 'echo {}')[0] == '' and ready('echo PUBLIC', 'echo {}')[3]  # no origin
            subprocess.run(['git', '-C', d, 'remote', 'add', 'origin', 'https://github.com/o/r'], check=True)
            assert ready('echo PUBLIC', 'echo {}') == ('o/r', True, True, '')
            assert ready('echo PRIVATE', missing) == ('o/r', False, False, '')             # not set up yet
            assert ready('echo PRIVATE', 'echo offline >&2; exit 1') == ('o/r', False, False, 'offline')
            assert ready(missing, 'echo {}') == ('o/r', False, False, 'gh: Not Found (HTTP 404)')  # no access
        finally:
            os.environ['PATH'] = before


def test_cloud_worktree():
    with tempfile.TemporaryDirectory() as d:
        def git(where, *args):
            subprocess.run(['git', '-C', f'{d}/{where}', '-c', 'user.name=t', '-c', 'user.email=t@t', *args], check=True, capture_output=True)
        os.makedirs(f'{d}/far')
        git('far', 'init', '-b', 'main')
        git('far', 'commit', '--allow-empty', '-m', 'one')
        subprocess.run(['git', 'clone', '-q', f'{d}/far', f'{d}/near'], check=True)
        git('far', 'checkout', '-b', 'claude/1-x')
        git('far', 'commit', '--allow-empty', '-m', 'two')
        root = os.path.realpath(f'{d}/near')
        made, error = ccc.cloud_worktree(root, 'claude/1-x')
        assert not error and made == f'{root}/.claude/worktrees/claude/1-x'
        assert subprocess.run(['git', '-C', made, 'log', '-1', '--format=%s'], capture_output=True, text=True).stdout == 'two\n'
        assert ccc.cloud_worktree(root, 'claude/1-x') == (made, '')                       # again: the same one
        assert ccc.cloud_worktree(root, 'gone')[0] is None


if __name__ == '__main__':
    for name, test in list(globals().items()):
        if name.startswith('test_'):
            test()
            print('ok', name)
