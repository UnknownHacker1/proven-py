"""The example on the front page: one function, three ways to run it.  Needs numba (pip install numba)."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import numba
from provenpy import proven

def factorial(n: int) -> int:
    r = 1
    for i in range(1, n + 1):
        r = r * i
    return r

fast, mine = numba.njit(factorial), proven(factorial)
assert mine.is_proven
print("Python", sys.version.split()[0], "Numba", numba.__version__)
for n in (20, 21, 25):
    print(f"factorial({n})  Python {factorial(n)}  Numba {fast(n)}  @proven {mine(n)}")
