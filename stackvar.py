import collections
import contextvars
import inspect
import uuid

from functools import wraps
from typing import (
    Any,
    Callable,
    Dict,
)
from typing import ForwardRef


class _Namespace:
    pass

class AUTO_NAMESPACE(_Namespace):
    pass


def send(*namespaces, **stack_variables):
    if not namespaces:
        raise StackVarTypeError('send() requires at least one namespace')
    namespaced_variables = {}
    for nspace in namespaces:
        for varn, value in stack_variables.items():
            namespaced_variables[_variable_to_key(nspace, varn)] = value
    return _storage.send_variables(namespaced_variables)


def solve_namespace(receiver):
    # https://docs.python.org/3/library/inspect.html#types-and-members
    if isinstance(receiver, str):
        return receiver
    elif isinstance(receiver, (Namespace, uuid.UUID)):
        return str(receiver)
    elif hasattr(receiver, '__qualname__'):
        while hasattr(receiver, '__wrapped__'):
            receiver = receiver.__wrapped__
        qualname = receiver.__qualname__
        lineno = ''
        if hasattr(receiver, '__code__'):
            lineno = f'.{receiver.__code__.co_firstlineno}'
        return f'{receiver.__module__}.{qualname}{lineno}'
    elif type(type(receiver)) == type:
        return f'{receiver.__module__}.{receiver.__class__.__name__}'
    raise StackVarTypeError(f'Cannot handle receiver type {type(receiver)}')


class Variable:
    pass


class Factory(Variable):
    pass


class receive:
    AUTO = AUTO_NAMESPACE
    def __init__(self, namespace=AUTO):
        self.namespace = namespace

    def _solve_namespace(self, method):
        if self.namespace == self.AUTO:
            return solve_namespace(method)
        return solve_namespace(self.namespace)

    def __call__(self, method):
        stack_variables = get_stack_variables(method)
        if not stack_variables:
            return method
        @wraps(method)
        def wrapper(*a, **kw):
            namespace = self._solve_namespace(method)
            variables = {_variable_to_key(namespace, n):v for n,v in stack_variables.items()}
            pos_to_param  = tuple((pos, name) for name, (anno, value, pos) in variables.items())
            first_pos = pos_to_param[0][0]
            last_pos = pos_to_param[-1][0]
            pos_to_param = collections.OrderedDict(pos_to_param)
            ##
            passed = set()
            if first_pos < len(a):
                for pos in range(first_pos, max(last_pos + 1, len(a))):
                    if pos in pos_to_param:
                        passed.add(pos_to_param[pos])
            for n in kw:
                # if k is already in kw
                # the error will raise when calling the method (as if undecorated)
                # we don't care here
                passed.add(_variable_to_key(namespace, n))
            non_passed = set(variables) - passed
            undeclared_diff = _storage.get_undeclared_diff(non_passed)
            if not undeclared_diff:
                # All variables are declared in the stackvar.namespace
                # No need to declare them in this scope
                for k in non_passed:
                    kw[_key_to_variable(k)] = _storage[k]
                return method(*a, **kw)
            # Gather variables and values
            undeclared_variables = {}
            missing = []
            for k in undeclared_diff:
                anno, value, pos = variables[k]
                if value == inspect.Parameter.empty:
                    # Gather non declared empty values (no default value)
                    # [(pos,name),...]
                    missing.append((variables[k][2], k))
                    continue
                if issubclass(anno, Factory):
                    # We declared the stack variable type as a factory
                    value = value()
                undeclared_variables[k] = value
            if missing:
                # Print in the right order
                missing = [repr(n) for _,n in sorted(missing)]
                # We try to mimic a standard TypeError output
                raise StackVarTypeError(f'{method.__name__}() missing {len(missing)} '
                                        'required positional stack variable'
                                        f'{"s" if len(missing) > 1 else ""}: {", ".join(missing)}')
            for k in non_passed:
                if k in _storage:
                    kw[_key_to_variable(k)] = _storage[k]
                else:
                    kw[_key_to_variable(k)] = undeclared_variables[k]
            return method(*a, **kw)
        return wrapper


class StackVarLookupError(LookupError):
    pass


class StackVarTypeError(TypeError):
    pass


def _variable_to_key(namespace, param_name):
    if not isinstance(namespace, str):
        namespace = solve_namespace(namespace)
    key = f'{namespace}|{param_name}'
    return key


def _key_to_variable(key):
    return key.split('|')[1]


class _VariablesStorage:
    def __init__(self):
        self._variables = contextvars.ContextVar('stackvar_variables', default=None)

    def send_variables(self, variables_dict: Dict[str,Any]):
        storage = self
        class WithCtx:
            def __init__(self):
                self._tokens = []
            def __enter__(self):
                current = storage._variables.get() or {}
                token = storage._variables.set({**current, **variables_dict})
                self._tokens.append(token)
                return variables_dict
            def __exit__(self, exc_type, exc_val, exc_tb):
                storage._variables.reset(self._tokens.pop())
        return WithCtx()

    def _get_variables(self):
        return self._variables.get() or {}

    def __getitem__(self, key):
        variables = self._get_variables()
        if key in variables:
            return variables[key]
        raise StackVarLookupError(f'stack variable {key!r} is not defined in context scope')

    def __contains__(self, key):
        return key in self._get_variables()

    def get_undeclared_diff(self, keys):
        variables = self._get_variables()
        if variables:
            diff = keys - set(variables)
            return diff
        return keys


_storage = _VariablesStorage()


class _empty:
    pass


def _lookup(namespace: Any,
           name: str,
           default: Any=_empty) -> Any:
    if namespace is None:
        raise StackVarTypeError('Please provide a namespace')
    key = _variable_to_key(namespace, name)
    if key in _storage:
        return _storage[key]
    if default != _empty:
        return default
    raise StackVarLookupError(f'Stack variable {key!r} is not defined in context scope')


def get(*args, **variables):
    """
    Examples:
        get('mynamespace', 'foo')   # lookup 'foo' stack variable in 'mynamespace',
                                    # raises StackVarLookupError if not found
        get('mynamespace', foo=10)  # same as above, using 10 as default if missing
        get(ns, foo=10, bar=20)     # multiple lookups, returns a tuple of values

    The namespace is required and can be a string or any object that
    `stackvar.solve_namespace` can handle (function, UUID, Namespace, ...).
    """
    if not variables:
        if len(args) != 2:
            raise StackVarTypeError(
                'Please provide a namespace and a variable name: get(namespace, name)')
        namespace, name = args
        default = _empty
    else:
        if len(args) > 1:
            raise StackVarTypeError(
                'Please provide 0 or 1 positional arguments when passing kwargs')
        if not args:
            raise StackVarTypeError(
                'Please provide a namespace: get(namespace, name=default)')
        namespace = args[0]
        if len(variables) == 1:
            name, default = next(iter(variables.items()))
        else:
            return tuple(_lookup(namespace, n, d) for n, d in variables.items())
    assert isinstance(name, str), f'Please provide variable name as string not {type(name)}'
    return _lookup(namespace, name, default)


class Namespace:
    def __init__(self, namespace):
        self.__namespace = namespace
    def __str__(self):
        return str(self.__namespace)
    def __getattr__(self, name):
        key = _variable_to_key(self.__namespace, name)
        if key in _storage:
            return _storage[key]
        raise AttributeError(f'Stack variable {name!r} undefined')
    def __getitem__(self, name):
        key = _variable_to_key(self.__namespace, name)
        return _storage[key]
    def __contains__(self, name):
        key = _variable_to_key(self.__namespace, name)
        return key in _storage


def get_stack_variables(method: Callable[..., Any]) -> Dict[str, Any]:
    sign = _get_typed_signature(method)
    variables_dict = collections.OrderedDict()
    for pos, (param_name, param) in enumerate(sign.parameters.items()):
        if issubclass(param.annotation, Variable):
            variables_dict[param_name] = param.annotation, param.default, pos
    return variables_dict


def _get_typed_signature(call: Callable[..., Any]) -> inspect.Signature:
    # From FastAPI (MIT License)
    # https://github.com/tiangolo/fastapi/blob/0.105.0/fastapi/dependencies/utils.py#L31
    signature = inspect.signature(call)
    globalns = getattr(call, "__globals__", {})
    typed_params = [
        inspect.Parameter(
            name=param.name,
            kind=param.kind,
            default=param.default,
            annotation=_get_typed_annotation(param, globalns),
        )
        for param in signature.parameters.values()
    ]
    typed_signature = inspect.Signature(typed_params)
    return typed_signature


def _get_typed_annotation(param: inspect.Parameter, globalns: Dict[str, Any]) -> Any:
    # From FastAPI (MIT License)
    annotation = param.annotation
    if isinstance(annotation, str):
        seen = set()
        while isinstance(annotation, str) and annotation not in seen:
            seen.add(annotation)
            try:
                annotation = eval(annotation, globalns)
            except NameError:
                return ForwardRef(annotation)
            if annotation is None:
                annotation = type(None)
    return annotation

