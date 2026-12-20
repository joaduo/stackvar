import functools
import sys

import pytest

import stackvar as sv


def _with_wraps(fn):
    @functools.wraps(fn)
    def inner(*a, **kw):
        return fn(*a, **kw) + '!'
    return inner


def _without_wraps(fn):
    def inner(*a, **kw):
        return fn(*a, **kw)
    return inner


def test_classmethod_and_staticmethod():
    class K:
        @classmethod
        @sv.receive()
        def cm(cls, foo: sv.Variable = 'default'):
            return foo

        @staticmethod
        @sv.receive()
        def sm(foo: sv.Variable = 'default'):
            return foo

    # each callable has its own AUTO namespace
    with sv.send(K.cm, foo='sent'):
        assert K.cm() == 'sent'
        assert K().cm() == 'sent'
    assert K.cm() == 'default'

    with sv.send(K.sm, foo='sent'):
        assert K.sm() == 'sent'
    assert K.sm() == 'default'


def test_receive_over_classmethod_raises():
    # @sv.receive() on top of @classmethod: the descriptor object itself is
    # passed to receive() and is not callable/introspectable on any version
    with pytest.raises(TypeError):
        class Bad:
            @sv.receive()
            @classmethod
            def cm(cls, foo: sv.Variable = 'default'):
                return foo


def test_receive_over_staticmethod():
    # staticmethod objects became callable in Python 3.10, so the "wrong"
    # order happens to work there; on 3.9 it raises TypeError at decoration
    if sys.version_info < (3, 10):
        with pytest.raises(TypeError):
            class Bad:
                @sv.receive()
                @staticmethod
                def sm(foo: sv.Variable = 'default'):
                    return foo
    else:
        class Bad:
            @sv.receive()
            @staticmethod
            def sm(foo: sv.Variable = 'default'):
                return foo

        with sv.send(Bad.sm, foo='sent'):
            assert Bad.sm() == 'sent'


def test_callable_instance():
    class Callable:
        def __call__(self, foo: sv.Variable = 'default'):
            return foo

    receiver = Callable()
    wrapped = sv.receive()(receiver)

    with sv.send(receiver, foo='sent'):
        assert wrapped() == 'sent'
    assert wrapped() == 'default'
    assert wrapped('explicit') == 'explicit'


def test_stacked_decorators_with_wraps():
    @sv.receive()
    @_with_wraps
    def receiver1(foo: sv.Variable = 'default'):
        return foo + '?'

    @_with_wraps
    @sv.receive()
    def receiver2(foo: sv.Variable = 'default'):
        return foo + '!'

    with sv.send(receiver1, foo='sent'):
        assert receiver1() == 'sent?!'
    with sv.send(receiver2, foo='sent'):
        assert receiver2() == 'sent!!'


def test_decorator_without_wraps_does_not_inject():
    # documented limitation: without functools.wraps, inspect.signature
    # sees (*a, **kw) and receive() finds no variables to inject
    @sv.receive()
    @_without_wraps
    def receiver(foo: sv.Variable = 'default'):
        return foo

    with sv.send(receiver, foo='sent'):
        assert receiver() == 'default'


def test_lambda_cannot_declare_variables():
    # lambdas cannot have annotations, so there is nothing to inject and
    # receive() returns the function undecorated
    receiver = sv.receive()(lambda foo='default': foo)

    with sv.send(receiver, foo='sent'):
        assert receiver() == 'default'


def test_functools_partial():
    ns = sv.Namespace('partial-test')

    def base(a, foo: sv.Variable = 'default'):
        return a, foo

    receiver = sv.receive(ns)(functools.partial(base, 'A'))
    with sv.send(ns, foo='sent'):
        assert receiver() == ('A', 'sent')
    assert receiver() == ('A', 'default')


def test_bound_method():
    class K:
        def method(self, foo: sv.Variable = 'default'):
            return foo

    k = K()
    # decorating an already-bound method drops `self` from the signature
    bound = sv.receive()(k.method)
    with sv.send(bound, foo='sent'):
        assert bound() == 'sent'
    assert bound() == 'default'
