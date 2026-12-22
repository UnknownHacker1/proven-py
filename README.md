# @proven

[![Fast Python that has to prove it's right. I changed min to max in the fast version, and it was refused.](docs/pictures/card.png)](https://unknownhacker1.github.io/proven-py/)

[Try to break it in your browser](https://unknownhacker1.github.io/proven-py/)

Put `@proven` on a Python function. It is translated to [Rattle](https://github.com/anthropics/rattle), proved to give the answer your Python gives, and compiled. When that can't be done, it stays plain Python and says why.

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
- The step from proved code to machine code. It uses Rattle's `--unproved` link, because a Python extension has no `main`.
- Rattle, a research preview that isn't meant for production.

A native call can't be stopped with Ctrl-C, and it ends the process if the system has no memory for a list it makes.

## What works

Parameters of type `int` and `list[int]`, results of type `int` or `bool`. `for`, `while`, `if`, `break`, `continue`, early returns, local lists made with `[x] * n`, `+ - * // %`, comparisons, `min`, `max`, `abs`, `len`, `range`. Divisors below 1 and negative indexes go to Python. Linux on x86-64 only.

Some long or odd functions can fail to prove. In random testing, 6 of 92 generated programs stayed plain Python for that reason.

Lists are copied in. An `array('q')` is read in place, which is much faster.

## Results

20 functions were fixed before the tool was written (`bench/twenty.py`, hash in `bench/LOCKED.sha256`).

    python3 bench/run20.py                   # prove, compare with CPython, time
    python3 tests/test_break.py              # inputs and functions meant to make it lie
    python3 tests/test_sabotage.py 0 3       # change the fast code, expect refusal (parts 0, 1, 2)
    python3 tests/fuzz_programs.py 1 20      # random Python programs (seed, count)

The demo page is `docs/`. Its verdicts were recorded by `docs/record.py`.

Made by [Abdelrahman Teima](https://github.com/UnknownHacker1) with Claude Code, which wrote most of the code. Not affiliated with Anthropic. Apache License 2.0.
