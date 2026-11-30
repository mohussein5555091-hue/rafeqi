"""One place that calls the MILP solver (scipy's HiGHS), and never from two threads at once.

The API runs requests in worker threads. HiGHS keeps its own thread pool as global state, and calling it from several
Python threads at the same moment corrupted memory on Windows: the server later crashed (access violation) or froze in
unrelated code such as an SQLite read (found 2026-11-30 with faulthandler stack dumps of the e2e server; also the old
"a full pytest run segfaults on Windows"). A solve takes milliseconds, so waiting for the lock costs nothing visible.
"""

import threading

from scipy.optimize import milp as _milp

_LOCK = threading.Lock()


def milp(*args, **kwargs):
    """scipy.optimize.milp, one call at a time across the whole process."""
    with _LOCK:
        return _milp(*args, **kwargs)
