"""Run one LiCSBAS step on Windows.

Two Windows shims. LiCSBAS asks multiprocessing for a 'fork' context, which Windows lacks. Its workers
read module globals, so a thread pool (which shares them) is a drop-in replacement.
usage: python licsbas.py LiCSBAS13_sb_inv.py [args...]
"""
import multiprocessing
import multiprocessing.dummy
import os
import runpy
import shutil
import sys
import types

LB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "LiCSBAS")
sys.path[:0] = [os.path.join(LB, "LiCSBAS_lib"), os.path.join(LB, "bin")]
_get_context = multiprocessing.get_context
multiprocessing.get_context = lambda method=None: (
    types.SimpleNamespace(Pool=multiprocessing.dummy.Pool) if method == "fork" else _get_context(method))

_symlink = os.symlink


def _symlink_or_copy(src, dst, *a, **k):
    # Windows needs admin rights for symlinks; LiCSBAS only links quick-look PNGs, so copy them
    try:
        _symlink(src, dst, *a, **k)
    except OSError:
        full = src if os.path.isabs(src) else os.path.join(os.path.dirname(dst), src)
        shutil.copyfile(full, dst)


os.symlink = _symlink_or_copy

script = os.path.join(LB, "bin", sys.argv[1])
sys.argv = [script] + sys.argv[2:]
runpy.run_path(script, run_name="__main__")
