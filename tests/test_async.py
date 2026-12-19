import asyncio
import threading
import time

import stackvar as sv


@sv.receive()
async def async_receiving_function(foo_value: sv.Variable = 'default'):
    return foo_value


@sv.receive()
def sync_receiving_function(foo_value: sv.Variable = 'default'):
    return foo_value


def test_concurrent_coroutines_are_isolated():
    async def main():
        async def coroutine_a():
            with sv.send(async_receiving_function, foo_value='A'):
                await asyncio.sleep(0.05)
                return await async_receiving_function()

        async def coroutine_b():
            await asyncio.sleep(0.01)
            return await async_receiving_function()

        return await asyncio.gather(coroutine_a(), coroutine_b())

    a, b = asyncio.run(main())
    assert a == 'A'
    assert b == 'default'


def test_nested_send_inside_coroutine():
    async def main():
        with sv.send(async_receiving_function, foo_value='outer'):
            assert await async_receiving_function() == 'outer'
            with sv.send(async_receiving_function, foo_value='inner'):
                assert await async_receiving_function() == 'inner'
            assert await async_receiving_function() == 'outer'
        assert await async_receiving_function() == 'default'

    asyncio.run(main())


def test_task_created_inside_context_inherits_variables():
    async def main():
        async def child():
            await asyncio.sleep(0.01)
            return await async_receiving_function()

        with sv.send(async_receiving_function, foo_value='sent'):
            return await asyncio.create_task(child())

    assert asyncio.run(main()) == 'sent'


def test_task_created_before_context_does_not_see_variables():
    async def main():
        ready = asyncio.Event()
        release = asyncio.Event()

        async def child():
            ready.set()
            await release.wait()
            return await async_receiving_function()

        task = asyncio.create_task(child())
        await ready.wait()
        with sv.send(async_receiving_function, foo_value='sent'):
            release.set()
            child_result = await task
            inside_result = await async_receiving_function()
        return inside_result, child_result

    inside_result, child_result = asyncio.run(main())
    assert inside_result == 'sent'
    assert child_result == 'default'


def test_exception_inside_context_restores_variables():
    async def main():
        try:
            with sv.send(async_receiving_function, foo_value='sent'):
                await async_receiving_function()
                raise RuntimeError('boom')
        except RuntimeError:
            pass
        assert await async_receiving_function() == 'default'

    asyncio.run(main())


def test_to_thread_receives_variables():
    async def main():
        with sv.send(sync_receiving_function, foo_value='sent'):
            return await asyncio.to_thread(sync_receiving_function)

    assert asyncio.run(main()) == 'sent'


def test_threads_do_not_leak_variables():
    barrier = threading.Barrier(2)
    results = {}

    def sender():
        with sv.send(sync_receiving_function, foo_value='sent'):
            barrier.wait()
            time.sleep(0.05)
            results['sender'] = sync_receiving_function()

    def listener():
        barrier.wait()
        results['listener'] = sync_receiving_function()

    threads = [threading.Thread(target=sender), threading.Thread(target=listener)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert results['sender'] == 'sent'
    assert results['listener'] == 'default'


if __name__ == '__main__':
    test_concurrent_coroutines_are_isolated()
    test_nested_send_inside_coroutine()
    test_task_created_inside_context_inherits_variables()
    test_task_created_before_context_does_not_see_variables()
    test_exception_inside_context_restores_variables()
    test_to_thread_receives_variables()
    test_threads_do_not_leak_variables()
