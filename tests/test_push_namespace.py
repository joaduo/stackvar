import stackvar as sv


def test():
    # Sending within a context
    with sv.push_namespace('custom_default', foo_value='sent'):
        assert intermediary_func1() == 'sent'
    # Using the default value
    assert receiving_function() == 'default'
    assert intermediary_func1() == 'default'
    with sv.push_namespace('custom_default', foo_value='sent'):
        # Overriding before dispatching
        assert intermediary_func1(override=True) == 'overriden'
    # Calling directly passing the value
    assert receiving_function(foo_value='passed') == 'passed'
    assert receiving_function('passed') == 'passed'

 
def intermediary_func1(override=False):
    if override:
        with sv.send(foo_value='overriden'):
            return intermediary_func2()
    return intermediary_func2()
 
 
def intermediary_func2():
    return receiving_function()


@sv.receive(sv.receive.CURRENT)
def receiving_function(foo_value: sv.Variable = 'default'):
    return foo_value


if __name__ == '__main__':
    test()
