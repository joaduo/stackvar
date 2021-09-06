import stackvar as sv


def test():
    """
    Check the namespace object
    """
    assert not hasattr(sv.namespace, 'foo_value')
    assert 'foo_value' not in sv.namespace
    # Sending withing a context
    with sv.send(foo_value='sent'):
        assert hasattr(sv.namespace, 'foo_value')
        assert 'foo_value' in sv.namespace
        assert sv.namespace.foo_value == 'sent'
        assert intermediary_func1() == 'sent'
    assert not hasattr(sv.namespace, 'foo_value')
    assert 'foo_value' not in sv.namespace

 
def intermediary_func1(override=False):
    if override:
        with sv.send(foo_value='overriden'):
            return intermediary_func2()
    return intermediary_func2()
 
 
def intermediary_func2():
    return receiving_function()


@sv.receive
def receiving_function(foo_value: sv.Variable):
    return foo_value


if __name__ == '__main__':
    test()
