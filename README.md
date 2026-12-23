# @proven

**A Python compiler that has to prove its work.**

[![Multiply every number from 1 to 21. Normal Python and @proven give 51090942171709440000. Numba gives -4249290049419214848.](docs/pictures/card.png)](https://unknownhacker1.github.io/proven-py/)

[How it works, in detail, with a version you can try to break](https://unknownhacker1.github.io/proven-py/)

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/UnknownHacker1/proven-py/blob/main/examples/try_proven.ipynb) Try it in your browser. Nothing to install, but you need a Google account.

Tools that make Python fast give you a second version of your code, and you have to trust that it still does the same thing. With `@proven`, the fast version can't run until there's a proof that it matches.

It's built for people who want the speed but can't live with a wrong answer. If it has to choose between fast and right, it picks right.

Put `@proven` on a function. It is translated to [Rattle](https://github.com/anthropics/rattle), proved to give the answer your Python gives, and compiled. When that can't be done, it stays plain Python and says why. When a number gets too big for the fast version, Python runs that call.

[Numba](https://numba.pydata.org) handles far more of Python than this does. Its integers wrap around when they get too big, which is a known tradeoff. The comparison above is [`bench/versus_numba.py`](bench/versus_numba.py) (Numba 0.68.1, default settings).

The goal is a compiler for all of Python where the fast version always has to prove it matches. Today it does whole numbers and lists of them.

```python
from provenpy import proven

@proven
def gcd(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return a

gcd(48, 36)          # native code
gcd(2**100, 2**90)   # too big for 64 bits, so Python runs it
```

The first import takes about 10 seconds per function. After that the result is cached.

## Install

You need x86-64 Linux (WSL works), Python (tested on 3.12), gcc, git, zstd and the Rattle compiler. Building Rattle takes hours, so this uses a build that someone else made, [rattleup](https://github.com/mikamika06/rattleup):

```sh
mkdir -p ~/.rattle && cd ~/.rattle
base=https://github.com/mikamika06/rattleup/releases/download/rattle-3237c1496
curl -fLO $base/rattle-x86_64-linux.tar.zst && curl -fLO $base/rattle-x86_64-linux.tar.zst.sha256
sha256sum rattle-x86_64-linux.tar.zst && cat rattle-x86_64-linux.tar.zst.sha256   # these should match
tar --zstd -xf rattle-x86_64-linux.tar.zst
git clone https://github.com/UnknownHacker1/proven-py && cd proven-py
python3 tests/test_break.py
```

If Rattle is somewhere else, set `RATTLE_HOME` to its folder. There is no package on PyPI: put the `provenpy` folder next to your code.

## What is proved

Your function becomes a set of equations, one for each loop: "from this state, the answer is the answer from the next state". The theorem says that for any functions that satisfy those equations, on integers of any size, if the fast code returns a value then that value is the answer. You can read it: `gcd.folder` holds `specs/Lib.antt` (the claim), `src/lib.rt` (the code) and `proofs/`.

Checks for 64-bit overflow, index range and zero division stay in the fast code. When one fires, Python runs the call again from the start. That is safe because these functions can't change anything outside themselves.

## What you have to trust

- `translate.py`, which writes the equations, and `semantics.antt`, which says what `//`, `%`, indexing and the rest mean.
- `glue.c`, the bridge to CPython.
- The step from proved code to machine code. The proof and Rattle's type check cover the code before that step. The link is `--unproved`, because Rattle's theorem about machine code only covers whole programs, not libraries.
- Rattle, a research preview that isn't meant for production.

A native call can't be stopped with Ctrl-C, and it ends the process if the system has no memory for a list it makes.

## What works

Parameters of type `int` and `list[int]`, results of type `int` or `bool`. `for`, `while`, `if`, `break`, `continue`, early returns, local lists made with `[x] * n`, `+ - * // %`, comparisons, `min`, `max`, `abs`, `len`, `range`.

Also `<<`, `>>`, `**` and `pow` with any amount, `&` with masks like 7 or 255, `~`, `divmod`, `math.gcd`, `bit_length`, `x in xs`, `xs.count(x)`, and `sum`, `min`, `max`, `any`, `all` over a list or a generator. Default values, `raise`, `assert`, `isinstance`, swaps and `x if c else y`. The translator turns these into ordinary loops and branches, so the rules in `semantics.antt` didn't grow.

Divisors below 1 and negative indexes go to Python. Linux on x86-64 only.

Some long or odd functions can fail to prove. A proof that needs more than 2 GB of memory is stopped, and the function stays plain Python (`PROVENPY_MEMORY_GB` changes the limit). In random testing, 6 of 44 generated programs stayed plain Python for those reasons.

Lists are copied in. An `array('q')` is read in place, which is much faster.

## Results

20 functions were fixed before the tool was written (`bench/twenty.py`, hash in `bench/LOCKED.sha256`).

    python3 bench/run20.py                   # prove, compare with CPython, time
    python3 tests/test_break.py              # inputs and functions meant to make it lie
    python3 tests/test_odd.py                # odd but legal Python, such as a yield after the return
    python3 tests/test_sabotage.py 0 3       # change the fast code, expect refusal (parts 0, 1, 2)
    python3 tests/test_wider.py              # shifts, defaults, raise, swaps and so on
    python3 tests/test_loops.py              # sum, max, any, gcd, big shifts and powers
    python3 examples/run.py                  # prove 139 real functions, compare with CPython
    python3 tests/fuzz_programs.py 1 20      # random Python programs (seed, count)

The demo page is `docs/`. Its verdicts were recorded by `docs/record.py`.

Made by [Abdelrahman Teima](https://github.com/UnknownHacker1) with Claude Code, which wrote most of the code. Not affiliated with Anthropic.

[Apache License 2.0](LICENSE). If you redistribute it or build on it, keep the [NOTICE](NOTICE) file. To cite it, use [CITATION.cff](CITATION.cff). The functions in `examples/` have their own [credits](examples/CREDITS.md).
