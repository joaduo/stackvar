import stackvar as sv
# import stackvar


def test():
    # Sending withing a context
    with sv.send(receiving_function, foo_value='sent'):
        assert intermediary_func1() == 'sent'
    # Overriding before dispatching
    assert intermediary_func1(override=True) == 'overriden'

 
def intermediary_func1(override=False):
    if override:
        with sv.send(receiving_function, foo_value='overriden'):
            return intermediary_func2()
    return intermediary_func2()
 
 
def intermediary_func2():
    return receiving_function()


def receiving_function():
    foo_value = sv.get(receiving_function, foo_value='default')
    assert foo_value == sv.get(receiving_function, 'foo_value')
    assert foo_value == sv.Namespace(receiving_function).foo_value
    return foo_value


if __name__ == '__main__':
    test()
