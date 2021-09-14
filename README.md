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

## Docs

Check examples at https://gitlab.com/joaduo/stackvar/-/tree/main/tests
