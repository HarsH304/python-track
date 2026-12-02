# Python surprises for a Go developer

I've written Go every day for a while, so I expected Python to feel easy. Mostly it did, but a few things
caught me out in my first week. Here are the five that stuck with me, and what I did about each.

## 1. Python doesn't care about my types

**In Go I expected:** wrong types mean the code won't compile.

**Python instead:** type hints are just notes. Python ignores them when it runs:

```python
def add(a: int, b: int) -> int:
    return a + b

add("2", "3")  # "23", no error
```

The hints say numbers, I passed strings, and Python just joined them.

**What I did:** I run `mypy --strict` on every change. It catches this before the code runs, like the Go
compiler would.

## 2. Floats get money wrong

**In Go I expected:** I'd use `shopspring/decimal` for money, and a float wouldn't sneak in.

**Python instead:** floats can't store most decimal numbers exactly:

```python
0.1 + 0.2                        # 0.30000000000000004
Decimal("0.1") + Decimal("0.2")  # Decimal('0.3')
```

And Pydantic quietly accepted a float for my `Decimal` price field.

**What I did:** every price is a `Decimal`, made from a string like `"62.45"`. My order model refuses
floats, and a test checks it.

## 3. A default list remembers old calls

**In Go I expected:** every call starts fresh.

**Python instead:** the default list is made once and shared by every call:

```python
def add_item(item, items=[]):
    items.append(item)
    return items

add_item("apple")   # ['apple']
add_item("banana")  # ['apple', 'banana']  the old apple is still there
```

**What I did:** I use `None` as the default and make a new list inside. `ruff` warns me if I forget.

```python
def add_item(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items
```

## 4. Zero looks like "nothing", and `is` isn't `==`

**In Go I expected:** I'd compare with `nil` or `0` directly, so it's clear what I mean.

**Python instead:** `0`, `""`, `[]` and `None` all count as false:

```python
price = 0
if not price:
    print("no price")  # prints, even though the price is 0
```

And `is` asks "the same object?", while `==` asks "the same value?":

```python
a = [1, 2]
b = [1, 2]
a == b  # True: same values
a is b  # False: two different lists
```

**What I did:** I write `if price is None` when I mean "no value", and use `==` to compare values. I only
use `is` for `None` and enums.

## 5. Errors fly, and the everyday syntax is new

**In Go I expected:** `val, err := f()` and `if err != nil` everywhere, `defer` for cleanup, and plain
`for` loops and `switch` for everything else.

**Python instead:** functions raise exceptions, and nobody forces me to catch them. They just travel up
until something does. The everyday syntax is different too, and a lot shorter:

```python
prices = ["62.45", "62.47", "62.50"]

on_tick = [Decimal(p) for p in prices if Decimal(p) % Decimal("0.05") == 0]  # a loop and a filter in one line
total = sum(Decimal(p) for p in prices)  # generator: lazy, no list built in memory
first, *rest = prices                    # unpacking: "62.45" and ["62.47", "62.50"]
prices[-1], prices[::-1]                 # slicing: Go has slices, but no negative indexes or steps
f"{symbol} @ {price}"                    # f-string, much nicer than fmt.Sprintf

match order:                             # like switch, but it can look inside the data
    case {"order_type": "MARKET"}:
        ...
    case {"order_type": "LIMIT", "price": price}:
        ...
```

**What I did:** `build_order` raises `ValueError` for every broken rule. Pydantic's `ValidationError` is
already a `ValueError`, so callers only catch one type, and my tests use `pytest.raises(ValueError)`. When I
wrap a lower-level error I use `raise ... from err`, which is my `%w`, and `with` takes the place of
`defer`. For the syntax, I use comprehensions where I'd write a short loop that builds a slice, f-strings
for messages, and `match` when the shape of the data decides what to do. I keep a plain `for` loop when a
one-liner gets hard to read.
