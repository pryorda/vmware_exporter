"""Tests for BranchingDeferred and parallelize."""
import pytest_twisted
from twisted.internet import defer
from twisted.python import failure

from vmware_exporter.defer import BranchingDeferred, parallelize


def test_late_subscriber_after_none_result():
    """None is a valid result, not an 'unresolved' marker."""
    bd = BranchingDeferred()
    results = []
    bd.callback(None)
    bd.addCallbacks(results.append, lambda f: results.append(f))
    assert results == [None]


def test_late_subscriber_after_failure():
    bd = BranchingDeferred()
    results = []
    bd.errback(RuntimeError("boom"))
    bd.addCallbacks(lambda r: results.append(("ok", r)),
                    lambda f: results.append(("err", f.value)))
    assert len(results) == 1
    assert results[0][0] == "err"
    assert isinstance(results[0][1], RuntimeError)


@pytest_twisted.inlineCallbacks
def test_parallelize_waits_for_all_branches():
    """A failing branch must not abandon its siblings."""
    finished = []

    @defer.inlineCallbacks
    def branch(value, fail=False):
        yield None
        if fail:
            raise RuntimeError("failed")
        finished.append(value)
        return value

    try:
        yield parallelize(branch(1, fail=True), branch(2))
    except defer.FirstError as error:
        assert isinstance(error.subFailure, failure.Failure)
        assert isinstance(error.index, int)
        assert error.index == 0
        assert isinstance(error.subFailure.value, RuntimeError)
    else:
        raise AssertionError("parallelize should have failed")

    assert finished == [2], "sibling branches must still complete"
