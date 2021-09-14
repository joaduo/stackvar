# stackvar

Dispatch function's parameters through the callstack omitting arguments on intermediary functions.

## Installing

https://pypi.org/project/stackvar/

```
pip install -U stackvar
```

## Example

```python
import stackvar

def test_stackvar():
    # sending within a context
    with stackvar.send(send_email, email='rsanchez@example.com'):
        foo()
    # Use default value
    send_email()
    # pass specific value
    send_email('jerry@example.com')

def foo():
    # intermediary function
    bar()

def bar():
    # intermediary function
    send_email()

@stackvar.receive()
def send_email(email: stackvar.Variable = 'morty@example.com'):
    print(f'Sending email to={email}')

if __name__ == '__main__':
    test_stackvar()
```

Will output

```
Sending email to=rsanchez@example.com
Sending email to=morty@example.com
Sending email to=jerry@example.com
```

## Cheatsheet

```python
import stackvar
import uuid

def cheat_sheet_doc():
    # Using namespace (recommended method)
    ns = stackvar.Namespace(uuid.uuid4())
    @stackvar.receive(ns)
    def send_email_ns(email: stackvar.Variable = 'morty@example.com'):
        print(f'Sending email to={email}')
    with stackvar.send(ns, email='rsanchez@example.com'):
        send_email_ns()

    # sending to function (automatic namespace, use in small scripts)
    @stackvar.receive()
    def send_email(email: stackvar.Variable = 'morty@example.com'):
        print(f'Sending email to={email}')
    with stackvar.send(send_email, email='rsanchez@example.com'):
        send_email()

    # Use global namespace (avoid using it, will be deprecated soon)
    @stackvar.receive(stackvar.GLOBAL_NAMESPACE)
    def send_email_global(email: stackvar.Variable = 'morty@example.com'):
        print(f'Sending email to={email}')
    with stackvar.send(email='rsanchez@example.com'):
        send_email_global()

    # Without decorator
    ns_uuid2 = stackvar.Namespace(uuid.uuid4())
    def send_email_nodecorator():
        email1 = ns_uuid2.email1
        # setting default value for a variable
        email2 = getattr(ns_uuid2, 'email2', 'jerry@example.com')
        print(f'Sending email1 to={email1} and {email2}')
    with stackvar.send(ns_uuid2, email1='rsanchez@example.com'):
        send_email_nodecorator()

    # No default values
    ns_uuid3 = stackvar.Namespace(uuid.uuid4())
    @stackvar.receive(ns_uuid3)
    def send_no_default(email1: stackvar.Variable, email2: stackvar.Variable):
        print(f'Sending={email1} and {email2}')
    with stackvar.send(ns_uuid3,
                       email1='rsanchez@example.com',
                       email2='summer@example.com'):
        send_no_default()


if __name__ == '__main__':
    cheat_sheet_doc()
```


## More docs

Check examples at https://gitlab.com/joaduo/stackvar/-/tree/main/tests
