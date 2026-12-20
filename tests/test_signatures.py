from typing import Callable, Optional

import pytest

import stackvar as sv


def test_keyword_only_variable():
    @sv.receive()
    def receiver(*, foo: sv.Variable = 'default'):
        return foo

    with sv.send(receiver, foo='sent'):
        assert receiver() == 'sent'
    assert receiver() == 'default'
    assert receiver(foo='explicit') == 'explicit'


def test_var_positional_before_keyword_only_variable():
    @sv.receive()
    def receiver(*args, foo: sv.Variable = 'default'):
        return args, foo

    with sv.send(receiver, foo='sent'):
        assert receiver() == ((), 'sent')
        # regression: extra positional args must not mark foo as passed
        assert receiver(1, 2, 3) == ((1, 2, 3), 'sent')
        assert receiver(1, 2, 3, foo='explicit') == ((1, 2, 3), 'explicit')


def test_positional_only_variable():
    @sv.receive()
    def receiver(foo: sv.Variable = 'default', /):
        return foo

    # explicit positional pass always works
    assert receiver('explicit') == 'explicit'
    # the declared default applies natively when nothing is sent
    assert receiver() == 'default'
    # injection is impossible for positional-only parameters
    with sv.send(receiver, foo='sent'):
        with pytest.raises(sv.StackVarTypeError):
            receiver()


def test_positional_only_required_variable():
    @sv.receive()
    def receiver(foo: sv.Variable, /):
        return foo

    assert receiver('explicit') == 'explicit'
    with pytest.raises(sv.StackVarTypeError, match='missing 1 required'):
        receiver()
    with sv.send(receiver, foo='sent'):
        with pytest.raises(sv.StackVarTypeError):
            receiver()


def test_variadic_variable_annotation_rejected():
    with pytest.raises(sv.StackVarTypeError):
        @sv.receive()
        def receiver(*args: sv.Variable):
            return args

    with pytest.raises(sv.StackVarTypeError):
        @sv.receive()
        def receiver2(**kwargs: sv.Variable):
            return kwargs


def test_non_class_annotations_are_ignored():
    @sv.receive()
    def receiver(x: Optional[int], y: 'list[int]', foo: sv.Variable = 'default'):
        return x, y, foo

    with sv.send(receiver, foo='sent'):
        assert receiver(1, [2]) == (1, [2], 'sent')
        assert receiver(x=3, y=[4]) == (3, [4], 'sent')


def test_callable_annotation_is_ignored():
    @sv.receive()
    def receiver(callback: Callable[[int], int], foo: sv.Variable = 'default'):
        return callback(1), foo

    with sv.send(receiver, foo='sent'):
        assert receiver(lambda i: i + 1) == (2, 'sent')


def test_unresolvable_annotation_rejected():
    with pytest.raises(sv.StackVarTypeError):
        @sv.receive()
        def receiver(x: 'DoesNotExist', foo: sv.Variable = 'default'):
            return foo


def test_mixed_parameter_kinds():
    @sv.receive()
    def receiver(a: sv.Variable, b=10, *, c: sv.Variable = 'C', d=20):
        return a, b, c, d

    with sv.send(receiver, a='A', c='c!'):
        assert receiver() == ('A', 10, 'c!', 20)
        # explicit positional for a
        assert receiver('pos') == ('pos', 10, 'c!', 20)
        # explicit keyword for a and c
        assert receiver(a='kw', c='x', d=3) == ('kw', 10, 'x', 3)
        # everything explicit
        assert receiver(1, 2, c='x', d=3) == (1, 2, 'x', 3)


def test_missing_required_variable_error():
    @sv.receive()
    def receiver(foo: sv.Variable, bar: sv.Variable = 'default'):
        return foo, bar

    with pytest.raises(sv.StackVarTypeError, match='missing 1 required'):
        receiver()
    with sv.send(receiver, foo='sent'):
        assert receiver() == ('sent', 'default')
        assert receiver('explicit') == ('explicit', 'default')
        assert receiver(foo='kw') == ('kw', 'default')


def test_invalid_calls_raise_native_typeerror():
    @sv.receive()
    def receiver(foo: sv.Variable = 'default'):
        return foo

    with pytest.raises(TypeError):
        receiver(1, 2)
    with pytest.raises(TypeError):
        receiver(unexpected=1)
    with pytest.raises(TypeError):
        receiver('positional', foo='keyword')
