"""The 20 test functions, fixed on 2026-12-22 before any of the tool was written.

Ordinary integer/list Python, written the way people write it. Do not edit to help the tool.
"""

def total(xs: list[int]) -> int:
    s = 0
    for x in xs:
        s += x
    return s

def sum_squares(xs: list[int]) -> int:
    s = 0
    for x in xs:
        s += x * x
    return s

def maximum(xs: list[int]) -> int:
    best = xs[0]
    for x in xs:
        if x > best:
            best = x
    return best

def count_above(xs: list[int], limit: int) -> int:
    n = 0
    for x in xs:
        if x > limit:
            n += 1
    return n

def poly_hash(xs: list[int]) -> int:
    h = 7
    for x in xs:
        h = (h * 31 + x) % 1000000007
    return h

def dot(xs: list[int], ys: list[int]) -> int:
    s = 0
    for i in range(len(xs)):
        s += xs[i] * ys[i]
    return s

def max_subarray(xs: list[int]) -> int:
    best = 0
    cur = 0
    for x in xs:
        cur = max(0, cur + x)
        best = max(best, cur)
    return best

def is_sorted(xs: list[int]) -> bool:
    for i in range(1, len(xs)):
        if xs[i - 1] > xs[i]:
            return False
    return True

def index_of(xs: list[int], target: int) -> int:
    for i in range(len(xs)):
        if xs[i] == target:
            return i
    return -1

def binary_search(xs: list[int], target: int) -> int:
    lo = 0
    hi = len(xs)
    while lo < hi:
        mid = (lo + hi) // 2
        if xs[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo

def gcd(a: int, b: int) -> int:
    while b != 0:
        a, b = b, a % b
    return a

def fib_mod(n: int, m: int) -> int:
    a, b = 0, 1
    for _ in range(n):
        a, b = b, (a + b) % m
    return a

def pow_mod(base: int, exp: int, m: int) -> int:
    result = 1
    base = base % m
    while exp > 0:
        if exp % 2 == 1:
            result = result * base % m
        base = base * base % m
        exp = exp // 2
    return result

def is_prime(n: int) -> bool:
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1
    return True

def collatz_steps(n: int) -> int:
    steps = 0
    while n > 1:
        if n % 2 == 0:
            n = n // 2
        else:
            n = 3 * n + 1
        steps += 1
    return steps

def digit_sum(n: int) -> int:
    s = 0
    while n > 0:
        s += n % 10
        n = n // 10
    return s

def count_inversions(xs: list[int]) -> int:
    n = 0
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            if xs[i] > xs[j]:
                n += 1
    return n

def coin_ways(coins: list[int], amount: int) -> int:
    ways = [0] * (amount + 1)
    ways[0] = 1
    for c in coins:
        for a in range(c, amount + 1):
            ways[a] = (ways[a] + ways[a - c]) % 1000000007
    return ways[amount]

def sieve_count(n: int) -> int:
    composite = [0] * (n + 1)
    count = 0
    for i in range(2, n + 1):
        if composite[i] == 0:
            count += 1
            for j in range(i * i, n + 1, i):
                composite[j] = 1
    return count

def edit_distance(a: list[int], b: list[int]) -> int:
    row = [0] * (len(b) + 1)
    for j in range(len(b) + 1):
        row[j] = j
    for i in range(1, len(a) + 1):
        diag = row[0]
        row[0] = i
        for j in range(1, len(b) + 1):
            old = row[j]
            if a[i - 1] == b[j - 1]:
                row[j] = diag
            else:
                row[j] = 1 + min(diag, row[j], row[j - 1])
            diag = old
    return row[len(b)]
