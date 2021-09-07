import stackvar as sv
import stackvar


def test():
    """
    Demo testing positional parameter
    """
    # Sending withing a context
    with sv.send_global(foo_value='sent'):
        assert intermediary_func1() == 'sent'
    # Overriding before dispatching
    assert intermediary_func1(override=True) == 'overriden'

 
def intermediary_func1(override=False):
    if override:
        with sv.send_global(foo_value='overriden'):
            return intermediary_func2()
    return intermediary_func2()
 
 
def intermediary_func2():
    return receiving_function()


def receiving_function():
    foo_value = stackvar.lookup_global('foo_value', 'default')
    return foo_value


if __name__ == '__main__':
    test()
