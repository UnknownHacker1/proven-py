# Copyright 2026 Abdelrahman Teima, https://github.com/UnknownHacker1/proven-py
# SPDX-License-Identifier: Apache-2.0
"""Translate a Python function into Rattle code, a specification of what Python computes, and loop invariants.

The specification is a set of flow equations, one per loop: "from this state, Python's answer is ...". The contract
says that if the fast code answers `Some v`, then v is Python's answer under those equations. `None` means
"hand this call back to Python" (a number would leave 64 bits, an index is out of range, a division by zero, ...).
"""
import ast, copy, inspect, re, textwrap

class Unsupported(Exception): pass

RESERVED = set("""add sub mul py_mod py_div py_abs lt le eq ne py_max py_min len at put repeated provenpy_entry fn let mut loop match if else
while for in as break continue return true false struct enum impl trait type use mod pub ref self static const move unsafe extern crate dyn box where async await
abbrev record data elim main specs proofs yield try do final macro override priv typeof unsized virtual abstract become super
size has place item nonzero decoded cond length pos not S IsPython Gives lib std core alloc proven""".split())

TYPES = ("int", "bool", "float", "complex", "str", "bytes", "list", "tuple", "dict", "set")
BUILTINS = ("len", "range", "min", "max", "abs", "isinstance", "divmod", "sum", "any", "all", "pow") + TYPES
INT, BOOL, LIST = "int", "bool", "list"
RUST = {INT: "i64", BOOL: "bool", LIST: "Vec<i64>"}
SPEC = {INT: "ℤ", BOOL: "Bool", LIST: "List ℤ"}

def lit(n):
    if not -2**63 < n < 2**63: raise Unsupported("a constant outside 64 bits")
    return (f"{n}i64" if n >= 0 else f"({n}i64)", f"(pos {n})" if n >= 0 else f"(negsuc {-n - 1})")

def number(e):
    """the value of an expression made only of whole-number constants, else None"""
    if isinstance(e, ast.Constant) and type(e.value) is int: return e.value
    if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.USub): x = number(e.operand); return None if x is None else -x
    if isinstance(e, ast.BinOp):
        a, b = number(e.left), number(e.right)
        if a is None or b is None or max(abs(a), abs(b)) >= 2**64: return None
        if isinstance(e.op, ast.Add): return a + b
        if isinstance(e.op, ast.Sub): return a - b
        if isinstance(e.op, ast.Mult): return a * b
        if isinstance(e.op, ast.Pow) and 0 <= b <= 64: return a ** b
    return None

# What may stand anywhere in the function, also where it is never reached: a `yield`, `global`, `import` or `del` there changes what Python does.
STATEMENTS = (ast.Return, ast.Raise, ast.Assert, ast.Assign, ast.AugAssign, ast.AnnAssign, ast.If, ast.For, ast.While, ast.Break, ast.Continue, ast.Pass, ast.Expr)
NOT_HERE = (ast.Yield, ast.YieldFrom, ast.Await, ast.Lambda, ast.NamedExpr)

def simpler(e):
    """x << 3 is x * 8, x >> 3 is x // 8, x & 7 is x % 8 and ~x is -1 - x, on whole numbers of any size and sign"""
    if (isinstance(e, ast.BinOp) and isinstance(e.op, (ast.LShift, ast.RShift, ast.BitAnd)) or isinstance(e, ast.UnaryOp)) and any(isinstance(x, ast.List) for x in ast.walk(e)): raise Unsupported("this operation on a list")
    if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Invert): return ast.BinOp(ast.Constant(-1), ast.Sub(), e.operand)
    if not isinstance(e, ast.BinOp): return None
    a, b = number(e.left), number(e.right)
    if isinstance(e.op, (ast.LShift, ast.RShift)) and b is not None and 0 <= b <= 62:
        return ast.BinOp(e.left, ast.Mult() if isinstance(e.op, ast.LShift) else ast.FloorDiv(), ast.Constant(2 ** b))
    if isinstance(e.op, ast.BitAnd):
        x, m = (e.left, b) if b is not None else (e.right, a)
        if m is not None and 0 <= m < 2**62 and m & (m + 1) == 0: return ast.BinOp(x, ast.Mod(), ast.Constant(m + 1))
    return None

class V:                                   # a value: its native atom, its spec expression, its type
    def __init__(s, n, p, t):
        if len(p) > 20000: raise Unsupported("too long a formula")
        s.n, s.p, s.t = n, p, t

class Forget(ast.stmt):                    # our own step: some temporary names end here
    def __init__(s, names): super().__init__(); s.names = names

def parse(text, **parts):
    """statements from text, with the names in `parts` replaced by names or expressions"""
    class Put(ast.NodeTransformer):
        def visit_Name(s, n):
            v = parts.get(n.id, n); return ast.Name(v, n.ctx) if isinstance(v, str) else copy.deepcopy(v)
    return [Put().visit(x) for x in ast.parse(inspect.cleandoc(text)).body]

class Unroll:
    """Operations that need a loop become one, placed just before their statement: x >> k, x ** k, sum(xs), max(xs), any(...), v in xs, ...
    Expressions have no side effects here, so working one out early can only hand the call back to Python, never change an answer.
    The claim has to hold for numbers of any size, since other code may be proved against it. So a shift's amount is only cut where that never matters:
    0 << k is 0, and 64 + abs(r) // 2 ** 62 is at least the number of bits in r."""
    def __init__(s, f):
        s.f = f; s.n = 0; s.pre = []; s.new = []
        s.own = {a.arg for a in ast.walk(f) if isinstance(a, ast.arg)} | {n.id for n in ast.walk(f) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    def run(s): s.f.body = s.block(s.f.body); return s.f
    def name(s): s.n += 1; x = f"made_{s.n}"; s.new.append(x); return x
    def add(s, text, **parts): s.pre += s.block(parse(text, **parts))

    def pull(s, e):
        """-> (the statements to run first, what is left of e, the names they made)"""
        old = s.pre, s.new; s.pre, s.new = [], []
        e = s.expr(e); got = s.pre, e, s.new; s.pre, s.new = old
        return got

    def expr(s, e):
        if not isinstance(e, ast.expr): return e
        if isinstance(e, ast.Call): x = s.scan(e)
        else: x = None
        if x is not None: return x
        if isinstance(e, (ast.GeneratorExp, ast.ListComp, ast.SetComp, ast.DictComp, ast.Lambda)): return e
        e = copy.copy(e)
        for k, v in ast.iter_fields(e): setattr(e, k, [s.expr(x) for x in v] if isinstance(v, list) else s.expr(v))
        if number(e) is not None: return e
        if isinstance(e, ast.BinOp) and simpler(e) is None:
            if isinstance(e.op, (ast.LShift, ast.RShift)):
                r, k, i = s.name(), s.name(), s.name()
                left = isinstance(e.op, ast.LShift)
                s.add(f"r = X\nk = K\nif k < 0: raise ValueError\nk = min(k, {'abs(r) * k' if left else '64 + abs(r) // 4611686018427387904'})\nfor i in range(k): r = r {'*' if left else '//'} 2", r=r, k=k, i=i, X=e.left, K=e.right); return ast.Name(r, ast.Load())
            if isinstance(e.op, ast.Pow) and not 0 <= (number(e.right) if number(e.right) is not None else -1) <= 64: return s.power(e.left, e.right)
        if isinstance(e, ast.Compare) and len(e.ops) == 1 and isinstance(e.ops[0], (ast.In, ast.NotIn)) and isinstance(e.comparators[0], ast.Name):
            r, x, v = s.name(), s.name(), s.name()
            s.add("x = X\nr = 0\nfor v in XS:\n    if v == x:\n        r = 1\n        break", r=r, x=x, v=v, X=e.left, XS=e.comparators[0])
            return ast.Compare(ast.Name(r, ast.Load()), [ast.Eq()], [ast.Constant(int(isinstance(e.ops[0], ast.In)))])
        return e

    def power(s, x, k):
        r, b, n = s.name(), s.name(), s.name()              # below 0 Python gives a float: its call
        s.add("""b = X
                 n = K
                 if n < 0: raise ValueError
                 r = 1
                 while n > 0:
                     if n % 2 == 1: r = r * b
                     n = n // 2
                     if n > 0: b = b * b""", r=r, b=b, n=n, X=x, K=k); return ast.Name(r, ast.Load())

    def scan(s, e):
        """a call that walks a list or a range, or None"""
        kw = {k.arg: k.value for k in e.keywords}; a = e.args
        if any(isinstance(x, ast.Starred) for x in a): return None
        if isinstance(e.func, ast.Attribute) and not kw:
            x, m = e.func.value, e.func.attr
            if m == "bit_length" and not a:
                r, q = s.name(), s.name(); s.add("q = abs(X)\nr = 0\nwhile q > 0:\n    q = q // 2\n    r = r + 1", r=r, q=q, X=s.expr(x)); return ast.Name(r, ast.Load())
            if m == "gcd" and isinstance(x, ast.Name) and x.id == "math" and "math" not in s.own and len(a) == 2:
                p, q = s.name(), s.name(); s.add("p = abs(X)\nq = abs(Y)\nwhile q > 0: p, q = q, p % q", p=p, q=q, X=s.expr(a[0]), Y=s.expr(a[1])); return ast.Name(p, ast.Load())
            if m == "count" and isinstance(x, ast.Name) and len(a) == 1:
                r, w, v = s.name(), s.name(), s.name(); s.add("w = X\nr = 0\nfor v in XS:\n    if v == w: r = r + 1", r=r, w=w, v=v, X=s.expr(a[0]), XS=x); return ast.Name(r, ast.Load())
            return None
        if not isinstance(e.func, ast.Name) or e.func.id in s.own: return None
        fn = e.func.id
        if fn == "pow" and not kw and len(a) == 2: return s.expr(ast.BinOp(a[0], ast.Pow(), a[1]))
        if fn == "pow" and not kw and len(a) == 3:
            r, b, n, m = (s.name() for _ in range(4))       # below 0 Python looks for an inverse: its call
            s.add("""b = X
                     n = K
                     m = M
                     if n < 0: raise ValueError
                     r = 1 % m
                     b = b % m
                     while n > 0:
                         if n % 2 == 1: r = r * b % m
                         n = n // 2
                         if n > 0: b = b * b % m""", r=r, b=b, n=n, m=m, X=s.expr(a[0]), K=s.expr(a[1]), M=s.expr(a[2])); return ast.Name(r, ast.Load())
        if fn not in ("sum", "min", "max", "any", "all") or not a: return None
        g = a[0]; made = isinstance(g, (ast.GeneratorExp, ast.ListComp))
        if not made and not isinstance(g, ast.Name): return None
        if fn == "sum": ok = len(a) <= 2 and not kw
        elif fn in ("min", "max"): ok = len(a) == 1 and set(kw) <= {"default"}
        else: ok = len(a) == 1 and not kw and not isinstance(g, ast.ListComp)     # any([...]) works out every item first
        if not ok: return None
        r, v = s.name(), s.name()
        if made:
            if len(g.generators) != 1 or g.generators[0].is_async or not isinstance(g.generators[0].target, ast.Name): return None
            c = g.generators[0]; old = c.target.id
            class Rename(ast.NodeTransformer):
                def visit_Name(q, n): return ast.Name(v, n.ctx) if n.id == old else n
            item = Rename().visit(copy.deepcopy(g.elt)); tests = [Rename().visit(copy.deepcopy(t)) for t in c.ifs]; over = s.expr(c.iter)
        else: item, tests, over = ast.Name(v, ast.Load()), [], g
        def each(body):
            for t in reversed(tests): body = [ast.If(t, body, [])]
            return s.block([ast.For(ast.Name(v, ast.Store()), over, body, [])])
        R = ast.Name(r, ast.Load())
        if fn == "sum":
            s.add("r = S", r=r, S=s.expr(a[1]) if len(a) == 2 else ast.Constant(0)); s.pre += each(parse("r = r + X", r=r, X=item)); return R
        if fn in ("any", "all"):
            s.add("r = N", r=r, N=ast.Constant(int(fn == "all"))); hit = item if fn == "any" else ast.UnaryOp(ast.Not(), item)
            s.pre += each([ast.If(hit, parse(f"r = {int(fn == 'any')}", r=r) + [ast.Break()], [])]); return ast.Compare(R, [ast.Eq()], [ast.Constant(1)])
        w, seen, d = s.name(), s.name(), s.name(); s.add("r = 0\nseen = 0", r=r, seen=seen)
        if "default" in kw: s.add("d = D", d=d, D=s.expr(kw["default"]))         # Python works it out also when it isn't needed, and it may raise
        s.pre += each(parse(f"w = X\nif seen == 0:\n    r = w\n    seen = 1\nelif w {'>' if fn == 'max' else '<'} r: r = w", w=w, r=r, seen=seen, X=item))
        if "default" in kw: s.add("if seen == 0: r = d", r=r, seen=seen, d=d)
        else: s.add("if seen == 0: raise ValueError", seen=seen)
        return R

    def needs(s, e): return bool(s.pull(e)[0])

    def block(s, body): return [y for x in body for y in s.stmt(x)]

    def stmt(s, x):
        if isinstance(x, ast.If):
            t = x.test
            if isinstance(t, ast.UnaryOp) and isinstance(t.op, ast.Not) and s.needs(t): return s.stmt(ast.If(t.operand, x.orelse or [ast.Pass()], x.body))
            if isinstance(t, ast.BoolOp) and any(map(s.needs, t.values[1:])):      # keep Python's short cut
                rest = t.values[1] if len(t.values) == 2 else ast.BoolOp(t.op, t.values[1:])
                inner = [ast.If(rest, x.body, x.orelse)]
                return s.stmt(ast.If(t.values[0], inner, x.orelse) if isinstance(t.op, ast.And) else ast.If(t.values[0], x.body, inner))
            pre, t, new = s.pull(t); gone = [Forget(new)] if new else []
            return pre + [ast.If(t, gone + s.block(copy.deepcopy(x.body)), gone + s.block(copy.deepcopy(x.orelse)))]
        if isinstance(x, ast.While):
            if not x.orelse and s.needs(x.test): return [ast.While(ast.Constant(True), s.block([ast.If(x.test, [ast.Pass()], [ast.Break()])] + x.body), [])]
            return [ast.While(x.test, s.block(x.body), x.orelse)]
        if isinstance(x, ast.For):
            pre, it, new = s.pull(x.iter); return pre + [ast.For(x.target, it, s.block(x.body), x.orelse)] + ([Forget(new)] if new else [])
        if isinstance(x, (ast.Return, ast.Assign)) and isinstance(x.value, ast.IfExp) and (s.needs(x.value.body) or s.needs(x.value.orelse)):
            def with_(v): y = copy.copy(x); y.value = v; return [y]
            return s.stmt(ast.If(x.value.test, with_(x.value.body), with_(x.value.orelse)))
        if isinstance(x, ast.Return) and isinstance(x.value, ast.BoolOp) and any(map(s.needs, x.value.values[1:])):
            v = x.value; first = v.values[0]
            if isinstance(first, ast.Compare) or isinstance(first, ast.UnaryOp) and isinstance(first.op, ast.Not):
                rest = [ast.Return(v.values[1] if len(v.values) == 2 else ast.BoolOp(v.op, v.values[1:]))]; end = [ast.Return(ast.Constant(isinstance(v.op, ast.Or)))]
                return s.stmt(ast.If(first, rest, end) if isinstance(v.op, ast.And) else ast.If(first, end, rest))
        if isinstance(x, ast.AugAssign) and isinstance(x.op, (ast.LShift, ast.RShift, ast.Pow)):
            return s.stmt(ast.Assign([x.target], ast.BinOp(ast.parse(ast.unparse(x.target), mode="eval").body, x.op, x.value)))
        if isinstance(x, (ast.Return, ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Assert)):
            x = copy.copy(x); pre = []; new = []
            to = getattr(x, "targets", [])                          # an index in a later target sees what the earlier ones have changed
            if (len(to) > 1 or any(isinstance(t, (ast.Tuple, ast.List)) for t in to)) and any(map(s.needs, to)): raise Unsupported("this index in an assignment to several targets")
            for k in ("value", "test", "target", "targets"):
                v = getattr(x, k, None)
                if isinstance(v, list): got = [s.pull(q) for q in v]; pre += [q for g in got for q in g[0]]; new += [q for g in got for q in g[2]]; setattr(x, k, [g[1] for g in got])
                elif v is not None: p, v, n = s.pull(v); pre += p; new += n; setattr(x, k, v)
            return pre + [x] + ([Forget(new)] if new and not isinstance(x, ast.Return) else [])
        return [x]

class Translator:
    def __init__(self, src, name=None):
        tree = ast.parse(textwrap.dedent(src))
        fs = [f for f in tree.body if isinstance(f, ast.FunctionDef) and name in (None, f.name)]
        if not fs: raise Unsupported("no such function")
        self.f = f = fs[0]; self.name = f.name
        if f.name in BUILTINS or f.name == "math": raise Unsupported(f"a function called {f.name}")
        if f.name in RESERVED or not f.name.isascii(): self.name = "f_" + "".join(c if c.isascii() else "u" for c in f.name)
        for n in ast.walk(f):
            if isinstance(n, (ast.Name, ast.arg)):
                x = n.id if isinstance(n, ast.Name) else n.arg
                if not x.isascii() or re.fullmatch(r"(i|end|step)_\d+|hold_\d+_\d+|made_\d+", x): raise Unsupported(f"the name {x}")
        for n in (n for x in f.body + f.args.defaults for n in ast.walk(x)):
            if isinstance(n, ast.stmt) and not isinstance(n, STATEMENTS) or isinstance(n, NOT_HERE): raise Unsupported(f"`{ast.unparse(n).splitlines()[0]}`")
            if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load) and n.id in BUILTINS: raise Unsupported(f"{n.id} is redefined")
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in {p.arg for p in ast.walk(f.args) if isinstance(p, ast.arg)}: raise Unsupported(f"{n.func.id} is a parameter and is called")
        a = f.args
        if a.vararg or a.kwarg or a.kwonlyargs or a.posonlyargs: raise Unsupported("only plain parameters")
        f = self.f = Unroll(f).run()
        self.params = []
        for p in a.args:
            t = ast.unparse(p.annotation) if p.annotation else ""
            if t not in ("int", "list[int]"): raise Unsupported(f"parameter {p.arg} needs the type int or list[int]")
            self.params.append((p.arg, LIST if t.startswith("list") else INT))
        self.tmp = 0; self.nloop = 0; self.eqs = []; self.at = None; self.loops = []; self.ret = None; self.size = 0
        lists = {p for p, t in self.params if t == LIST}; self.scanned = set()     # lists that some loop walks through
        for n in ast.walk(f):
            if isinstance(n, (ast.For, ast.While)):
                self.scanned |= {m.id for m in ast.walk(n.iter if isinstance(n, ast.For) else n.test) if isinstance(m, ast.Name)} & lists
                if isinstance(n, ast.For) and isinstance(n.iter, ast.Call): self.scanned |= lists
        mutated = {n.value.id for n in ast.walk(f) if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and isinstance(n.value, ast.Name)}
        for p, t in self.params:
            if p in mutated: raise Unsupported(f"it changes the caller's list {p}")

    # ---- small helpers
    def fresh(self, h="t"): self.tmp += 1; return f"{h}{self.tmp}"
    def line(self, ind, s):
        self.size += 1
        if self.size > 4000: raise Unsupported("too many paths")
        self.out.append("    " * ind + s); self.region.append(self.at)

    # ---- expressions. `k` receives the value; guards wrap the spec text that k returns.
    def call(self, ind, fn, args, t, spec, guard, k):
        x = self.fresh()
        self.line(ind, f"let Some({x}) = {fn}({', '.join(args)}) else {{ return None; }};")
        rest = k(V(x, spec, t))
        return f"cond {guard} ({rest}) None" if guard else rest

    def pure(self, ind, fn, args, t, spec, k):
        x = self.fresh(); self.line(ind, f"let {x} = {fn}({', '.join(args)});")
        return k(V(x, spec, t))

    def known(self, e, env):
        """isinstance on a whole number has one answer: the glue only lets plain ints in"""
        if isinstance(e, ast.Call) and isinstance(e.func, ast.Name) and e.func.id == "isinstance" and "isinstance" not in env and len(e.args) == 2 and not e.keywords and isinstance(e.args[0], ast.Name) and e.args[0].id in env:
            ts = e.args[1].elts if isinstance(e.args[1], ast.Tuple) else [e.args[1]]; t = env[e.args[0].id].t
            if t != LIST and all(isinstance(x, ast.Name) and x.id in TYPES and x.id not in env for x in ts):
                return ast.Constant(bool({x.id for x in ts} & ({"int"} if t == INT else {"int", "bool"})))
        return e

    def give_up(self, ind):                 # Python takes the call: it will raise the error, or return the None
        self.line(ind, "return None;"); return "None"

    def expr(self, e, env, ind, k):
        e = self.known(e, env)
        if isinstance(e, ast.BinOp) and number(e) is not None: return k(V(*lit(number(e)), INT))
        if simpler(e) is not None: return self.expr(simpler(e), env, ind, k)
        if isinstance(e, ast.IfExp): return self.branch(e.test, env, ind, lambda i: self.expr(e.body, env, i, k), lambda i: self.expr(e.orelse, env, i, k))
        if isinstance(e, ast.Constant):
            if e.value is True or e.value is False:
                w = "true" if e.value else "false"; return k(V(w, w, BOOL))
            if type(e.value) is int: return k(V(*lit(e.value), INT))
            raise Unsupported(f"the constant {e.value!r}")
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.USub):
            if isinstance(e.operand, ast.Constant) and type(e.operand.value) is int: return k(V(*lit(-e.operand.value), INT))
            return self.expr(ast.BinOp(ast.Constant(0), ast.Sub(), e.operand), env, ind, k)
        if isinstance(e, ast.Name):
            if e.id not in env: raise Unsupported(f"{e.id} may not have a value here")
            return k(env[e.id])
        if isinstance(e, ast.BinOp): return self.binop(e, env, ind, k)
        if isinstance(e, ast.Compare) and len(e.ops) == 1: return self.expr(e.left, env, ind, lambda a: self.expr(e.comparators[0], env, ind, lambda b: self.compare(e.ops[0], a, b, ind, k)))
        if isinstance(e, ast.Subscript) and not isinstance(e.slice, ast.Slice):
            def got(l, i):
                self.want(l, LIST); self.want(i, INT)
                return self.call(ind, "at", [self.ref(l), i.n], INT, f"(item {l.p} {i.p})", f"(has {l.p} {i.p})", k)
            return self.expr(e.value, env, ind, lambda l: self.expr(e.slice, env, ind, lambda i: got(l, i)))
        if isinstance(e, ast.Call) and isinstance(e.func, ast.Name) and not e.keywords and e.func.id not in env:
            fn = e.func.id
            if fn == "len" and len(e.args) == 1:
                def ln(l): self.want(l, LIST); return self.pure(ind, "len", [self.ref(l)], INT, f"(size {l.p})", k)
                return self.expr(e.args[0], env, ind, ln)
            if fn in ("min", "max") and len(e.args) >= 2:
                def fold(acc, rest):
                    if not rest: return k(acc)
                    def two(b):
                        self.want(acc, INT); self.want(b, INT)
                        return self.pure(ind, "py_" + fn, [acc.n, b.n], INT, f"(py_{fn} {acc.p} {b.p})", lambda v: fold(v, rest[1:]))
                    return self.expr(rest[0], env, ind, two)
                return self.expr(e.args[0], env, ind, lambda a: fold(a, e.args[1:]))
            if fn == "abs" and len(e.args) == 1:
                return self.expr(e.args[0], env, ind, lambda a: self.call(ind, "py_abs", [a.n], INT, f"(py_abs {a.p})", None, k))
        raise Unsupported(f"the expression {ast.unparse(e)}")

    def want(self, v, t):
        if v.t != t: raise Unsupported(f"a {v.t} where a {t} is needed")
    def ref(self, l): return l.n if l.n.startswith("p_") else "&" + l.n

    def binop(self, e, env, ind, k):
        if isinstance(e.op, ast.Mult) and isinstance(e.left, ast.List) and len(e.left.elts) == 1:
            def mk(x, n):
                self.want(x, INT); self.want(n, INT)
                return self.call(ind, "repeated", [x.n, n.n], LIST, f"(repeated {x.p} {n.p})", None, k)
            return self.expr(e.left.elts[0], env, ind, lambda x: self.expr(e.right, env, ind, lambda n: mk(x, n)))
        if isinstance(e.op, ast.Pow):
            p = number(e.right)
            if p is None or not 0 <= p <= 64: raise Unsupported("a power that isn't a small constant")
            def power(x):
                self.want(x, INT)
                def more(acc, n): return k(acc) if n == 0 else self.call(ind, "mul", [acc.n, x.n], INT, f"({acc.p} *ℤ {x.p})", None, lambda v: more(v, n - 1))
                return k(V(*lit(1), INT)) if p == 0 else more(x, p - 1)
            return self.expr(e.left, env, ind, power)
        ops = {ast.Add: ("add", "+ℤ"), ast.Sub: ("sub", "-ℤ"), ast.Mult: ("mul", "*ℤ")}
        def do(a, b):
            self.want(a, INT); self.want(b, INT)
            if type(e.op) in ops:
                fn, op = ops[type(e.op)]; return self.call(ind, fn, [a.n, b.n], INT, f"({a.p} {op} {b.p})", None, k)
            if isinstance(e.op, (ast.Mod, ast.FloorDiv)):
                fn = "py_mod" if isinstance(e.op, ast.Mod) else "py_div"
                return self.call(ind, fn, [a.n, b.n], INT, f"({fn} {a.p} {b.p})", f"(nonzero {b.p})", k)
            raise Unsupported(f"the operator in {ast.unparse(e)}")
        return self.expr(e.left, env, ind, lambda a: self.expr(e.right, env, ind, lambda b: do(a, b)))

    def compare(self, op, a, b, ind, k):
        self.want(a, INT); self.want(b, INT)
        tab = {ast.Lt: ("lt", 0), ast.Gt: ("lt", 1), ast.LtE: ("le", 0), ast.GtE: ("le", 1), ast.Eq: ("eq", 0), ast.NotEq: ("ne", 0)}
        if type(op) not in tab: raise Unsupported("this comparison")
        fn, swap = tab[type(op)]
        if swap: a, b = b, a
        return self.pure(ind, fn, [a.n, b.n], BOOL, f"({fn} {a.p} {b.p})", k)

    # ---- a condition: `yes` and `no` write each side and return its spec
    def branch(self, e, env, ind, yes, no):
        e = self.known(e, env)
        if isinstance(e, ast.Compare) and len(e.ops) == 1 and isinstance(e.ops[0], (ast.In, ast.NotIn)) and isinstance(e.comparators[0], (ast.Tuple, ast.List, ast.Set)):
            xs = e.comparators[0].elts
            if not isinstance(e.left, ast.Name) or not xs or any(number(x) is None for x in xs): raise Unsupported("`in`, except a variable among constants")
            if isinstance(e.ops[0], ast.NotIn): yes, no = no, yes
            tests = [ast.Compare(e.left, [ast.Eq()], [x]) for x in xs]
            return self.branch(tests[0] if len(tests) == 1 else ast.BoolOp(ast.Or(), tests), env, ind, yes, no)
        if isinstance(e, ast.BoolOp):
            first, rest = e.values[0], e.values[1:]
            tail = rest[0] if len(rest) == 1 else ast.BoolOp(e.op, rest)
            if isinstance(e.op, ast.And): return self.branch(first, env, ind, lambda i: self.branch(tail, env, i, yes, no), no)
            return self.branch(first, env, ind, yes, lambda i: self.branch(tail, env, i, yes, no))
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not): return self.branch(e.operand, env, ind, no, yes)
        if isinstance(e, ast.Compare) and len(e.ops) > 1:
            parts = [ast.Compare(l, [o], [r]) for l, o, r in zip([e.left] + e.comparators, e.ops, e.comparators)]
            return self.branch(ast.BoolOp(ast.And(), parts), env, ind, yes, no)
        if isinstance(e, ast.Constant) and type(e.value) in (bool, int): return (yes if e.value else no)(ind)
        def test(c):
            if c.t == LIST: return self.pure(ind, "len", [self.ref(c)], INT, f"(size {c.p})", test)
            if c.t == INT: return self.pure(ind, "ne", [c.n, "0i64"], BOOL, f"(ne {c.p} (pos 0))", test)
            self.want(c, BOOL)
            self.line(ind, f"if {c.n} {{"); a = yes(ind + 1)
            self.line(ind, "} else {"); b = no(ind + 1); self.line(ind, "}")
            return f"cond {c.p} ({a}) ({b})"
        return self.expr(e, env, ind, test)

    # ---- statements, each path followed to its end. ctx: what falling off, `break` and `continue` do.
    def block(self, stmts, env, ind, ctx):
        r = self.block_(stmts, env, ind, ctx)
        if len(r) > 3000000: raise Unsupported("too long a claim")
        return r

    def block_(self, stmts, env, ind, ctx):
        if not stmts: return ctx["end"](env, ind)
        s, rest = stmts[0], stmts[1:]
        go = lambda env2: self.block(rest, env2, ind, ctx)
        if isinstance(s, Forget): return go({x: v for x, v in env.items() if x not in s.names})
        if isinstance(s, ast.Pass) or isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant): return go(env)
        if isinstance(s, ast.Return):
            if s.value is None or isinstance(s.value, ast.Constant) and s.value.value is None: return self.give_up(ind)
            def ret(v):
                if v.t == LIST: raise Unsupported("returning a list")
                if self.ret not in (None, v.t): raise Unsupported("returns of two types")
                self.ret = v.t; self.line(ind, f"return Some({v.n});"); return f"Some {v.p}"
            def truth(e): return isinstance(e, ast.Compare) or isinstance(e, ast.Constant) and type(e.value) is bool or isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not) or isinstance(e, ast.BoolOp) and all(map(truth, e.values))
            if isinstance(s.value, ast.BoolOp) and not truth(s.value): raise Unsupported("`and`/`or` between numbers, which gives a number")
            if isinstance(s.value, (ast.BoolOp,)) or isinstance(s.value, ast.UnaryOp) and isinstance(s.value.op, ast.Not) or isinstance(s.value, ast.Compare) and (len(s.value.ops) > 1 or isinstance(s.value.ops[0], (ast.In, ast.NotIn))):
                r = lambda w: (lambda i: self.block([ast.Return(ast.Constant(w))], env, i, ctx))
                return self.branch(s.value, env, ind, r(True), r(False))
            return self.expr(s.value, env, ind, ret)
        if isinstance(s, ast.Raise): return self.give_up(ind)
        if isinstance(s, ast.Assert): return self.branch(s.test, env, ind, lambda i: self.block(rest, env, i, ctx), self.give_up)
        if isinstance(s, ast.AugAssign): return self.block([ast.Assign([s.target], ast.BinOp(ast.parse(ast.unparse(s.target), mode="eval").body, s.op, s.value))] + rest, env, ind, ctx)
        if isinstance(s, ast.AnnAssign) and s.value is not None: return self.block([ast.Assign([s.target], s.value)] + rest, env, ind, ctx)
        if isinstance(s, ast.Assign) and len(s.targets) == 1:
            t = s.targets[0]
            if isinstance(t, ast.Name): return self.expr(s.value, env, ind, lambda v: go(self.bind(env, t.id, v, ind)))
            if isinstance(t, ast.Tuple) and isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Name) and s.value.func.id == "divmod" and "divmod" not in env and len(s.value.args) == 2 and not s.value.keywords:
                s = ast.Assign(s.targets, ast.Tuple([ast.BinOp(s.value.args[0], op, s.value.args[1]) for op in (ast.FloorDiv(), ast.Mod())]))
            if isinstance(t, ast.Tuple) and isinstance(s.value, ast.Tuple) and len(t.elts) == len(s.value.elts) and all(isinstance(x, (ast.Name, ast.Subscript)) for x in t.elts):
                return self.several(t.elts, s.value.elts, rest, env, ind, ctx)
            if isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and not isinstance(t.slice, ast.Slice):
                name = t.value.id
                def put(v, i):
                    l = env[name] if name in env else None
                    if l is None or l.t != LIST: raise Unsupported("writing to something that isn't a local list")
                    self.want(v, INT); self.want(i, INT)
                    self.line(ind, f"if !put(&mut {l.n}, {i.n}, {v.n}) {{ return None; }}")
                    return f"cond (has {l.p} {i.p}) ({go({**env, name: V(l.n, f'(put {l.p} {i.p} {v.p})', LIST)})}) None"
                return self.expr(s.value, env, ind, lambda v: self.expr(t.slice, env, ind, lambda i: put(v, i)))
        if isinstance(s, ast.Assign) and len(s.targets) > 1 and all(isinstance(t, (ast.Name, ast.Subscript)) for t in s.targets):
            return self.several(s.targets, [s.value], rest, env, ind, ctx)
        if isinstance(s, ast.If):
            return self.branch(s.test, env, ind, lambda i: self.block(s.body + rest, env, i, ctx), lambda i: self.block(s.orelse + rest, env, i, ctx))
        if isinstance(s, ast.Break) and ctx.get("break"): return ctx["break"](env, ind)
        if isinstance(s, ast.Continue) and ctx.get("continue"): return ctx["continue"](env, ind)
        if isinstance(s, ast.While) and not s.orelse: return self.loop(s.test, s.body, None, env, ind, rest, ctx)
        if isinstance(s, ast.For) and not s.orelse and isinstance(s.target, ast.Name): return self.for_(s, env, ind, rest, ctx)
        raise Unsupported(f"the statement `{ast.unparse(ast.fix_missing_locations(s)).splitlines()[0]}`")

    def several(self, targets, values, rest, env, ind, ctx):
        """All the values first, then the targets from left to right, as Python does."""
        n = self.nsev = getattr(self, "nsev", 0) + 1; hold = [f"hold_{n}_{j}" for j in range(len(values))]
        def each(vals):
            if len(vals) < len(values): return self.expr(values[len(vals)], env, ind, lambda v: each(vals + [v]))
            e2 = dict(env)
            for h, v in zip(hold, vals):
                if v.t == LIST: raise Unsupported("a list in an assignment to several names")
                e2[h] = v
            sets = [ast.Assign([t], ast.Name(hold[j if len(values) > 1 else 0], ast.Load())) for j, t in enumerate(targets)]
            return self.block(sets + [Forget(hold)] + rest, e2, ind, ctx)
        return each([])

    def bind(self, env, name, v, ind):
        if name in env and env[name].t != v.t: raise Unsupported(f"{name} changes type")
        if v.t == LIST:
            if not v.n.startswith("t"): raise Unsupported("two names for one list")
            self.line(ind, f"let mut w_{v.n} = {v.n};"); v = V("w_" + v.n, v.p, LIST)
            if name in env: raise Unsupported(f"{name} is given a second list")
        return {**env, name: v}

    def for_(self, s, env, ind, rest, ctx):
        h = f"_{self.nloop}"; it = s.iter
        if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "range" and 1 <= len(it.args) <= 3:
            a = it.args; lo, hi, st = (ast.Constant(0), a[0], ast.Constant(1)) if len(a) == 1 else (a[0], a[1], a[2] if len(a) == 3 else ast.Constant(1))
            whole = lambda x: isinstance(x, ast.Constant) and type(x.value) is int and x.value > 0
            down = isinstance(st, ast.UnaryOp) and isinstance(st.op, ast.USub) and whole(st.operand)
            if it.keywords or not down and not whole(st) and not isinstance(st, ast.Name): raise Unsupported("this range")
            I, H, S = ast.Name("i" + h), ast.Name("end" + h), ast.Name("step" + h)
            const = down or isinstance(st, ast.Constant)
            step = st if const else S
            def start(x, y, z):
                self.want(x, INT); self.want(y, INT); self.want(z, INT)
                e2 = {**env, I.id: x, H.id: y}
                if not const: e2[S.id] = z
                test = ast.Compare(H if down else I, [ast.Lt()], [I if down else H])
                body = [ast.Assign([s.target], I)] + s.body
                inc = ast.Assign([I], ast.BinOp(I, ast.Add(), step))
                go = lambda i: self.loop(test, body, inc, e2, i, rest, ctx)
                if const: return go(ind)
                self.line(ind, f"if !lt(0i64, {z.n}) {{ return None; }}")     # a step below 1 goes back to Python
                return f"cond (lt (pos 0) {z.p}) ({go(ind)}) None"
            return self.expr(lo, env, ind, lambda x: self.expr(hi, env, ind, lambda y: self.expr(st, env, ind, lambda z: start(x, y, z))))
        if isinstance(it, ast.Name) and it.id in env and env[it.id].t == LIST:
            I = ast.Name("i" + h); xs = ast.Name(it.id)
            test = ast.Compare(I, [ast.Lt()], [ast.Call(ast.Name("len"), [xs], [])])
            body = [ast.Assign([s.target], ast.Subscript(xs, I, ast.Load()))] + s.body
            return self.loop(test, body, ast.Assign([I], ast.BinOp(I, ast.Add(), ast.Constant(1))), {**env, I.id: V("0i64", "(pos 0)", INT)}, ind, rest, ctx)
        raise Unsupported(f"looping over {ast.unparse(it)}")

    def loop(self, test, body, inc, env, ind, rest, ctx):
        n = self.nloop; self.nloop += 1
        params = {p for p, t in self.params if t == LIST}
        state = [x for x in env if x not in params]
        nat = lambda x: "v_" + x if env[x].t != LIST else env[x].n
        args = " ".join(env[x].p for x in state)
        fresh = [(x, f"t_{self.fresh('q')}") for x in state if env[x].t != LIST and env[x].n != nat(x)]
        for x, t in fresh: self.line(ind, f"let {t}: {RUST[env[x].t]} = {env[x].n};")
        for x, t in fresh:
            if nat(x) in self.decl: self.line(ind, f"{nat(x)} = {t};")
            else: self.line(ind, f"let mut {nat(x)}: {RUST[env[x].t]} = {t};")
        saved = self.decl; self.decl = self.decl | {nat(x) for x in state if env[x].t != LIST}
        head = {**env, **{x: V(nat(x), "s_" + x, env[x].t) for x in state}}
        types = [(x, env[x].t) for x in state]
        self.loops.append((n, [(x, nat(x)) for x in state]))
        def again(e, i):
            ch = [(x, f"t_{self.fresh('q')}") for x in state if env[x].t != LIST and e[x].n != nat(x)]
            for x, t in ch: self.line(i, f"let {t}: {RUST[env[x].t]} = {e[x].n};")
            for x, t in ch: self.line(i, f"{nat(x)} = {t};")
            self.line(i, f"continue 'l{n};"); return f"L{n} " + " ".join(e[x].p for x in state)
        out = lambda e, i: self.block(rest, e, i, ctx)      # what follows the loop is written at each way out of it
        step = again if inc is None else lambda e, i: self.block([inc], e, i, {"end": again})
        self.line(ind, f"'l{n}: loop {{")
        before, self.at = self.at, n
        eq = self.branch(test, head, ind + 1, lambda i: self.block(body, head, i, {"end": step, "continue": step, "break": out}), lambda i: out(head, i))
        self.at = before
        self.line(ind, "}")
        self.eqs.append((f"L{n}", types, eq)); self.decl = saved
        return f"L{n} {args}"

    # ---- the whole function
    def run(self):
        self.out = []; self.region = []; self.at = None; self.decl = set()
        env = {p: V("p_" + p, "s_" + p, t) for p, t in self.params}
        def fell(e, i): raise Unsupported("it can end without a return")
        start = self.block(self.f.body, env, 1, {"end": fell})
        if self.ret is None: raise Unsupported("it never returns a number")
        R = SPEC[self.ret]; N = self.name; ps = self.params
        lists = [p for p, t in ps if t == LIST]
        ftype = lambda types: " → ".join([SPEC[t] for _, t in types] + [f"Option {R}"])
        eqs = [("S", [(p, t) for p, t in ps if t != LIST], start)] + self.eqs
        ks = " ".join(f"({k} : {ftype(ts)})" for k, ts, _ in eqs); kn = " ".join(k for k, _, _ in eqs)
        lb = " ".join(f"(s_{p} : List ℤ)" for p in lists); ln = " ".join(f"s_{p}" for p in lists)
        spec = []
        eqs.sort(key=lambda e: (e[0] != "S", len(e[0]), e[0]))
        ks = " ".join(f"({k} : {ftype(ts)})" for k, ts, _ in eqs); kn = " ".join(k for k, _, _ in eqs)
        for k, ts, body in eqs:
            q = " ".join(f"(s_{x} : {SPEC[t]})" for x, t in ts); a = " ".join(f"s_{x}" for x, _ in ts)
            allp = " ".join(filter(None, [lb, ks])); given = " ".join(filter(None, [ln, kn]))
            spec += [f"unfoldable pub Step{k} : {allp} {q} → Option {R}", f"Step{k} {given} {a} =", f"    {body}", "",
                     f"abbrev pub Eq{k} : {allp} → Type 0", f"Eq{k} {given} = {(q + ' → ') if q else ''}{k} {a} ≡ Step{k} {given} {a}", ""]
        hyps = " → ".join(f"Eq{k} {ln} {kn}" for k, _, _ in eqs)
        pb = " ".join(f"(s_{p} : {SPEC[t]})" for p, t in ps); pn = " ".join(f"s_{p}" for p, _ in ps)
        sa = " ".join(f"s_{p}" for p, t in ps if t != LIST)
        spec += ["-- If the fast code answers v, then v is what Python's own steps lead to.",
                 f"abbrev pub IsPython : {pb} (result : Option {R}) → Type 0",
                 f"IsPython {pn} result = {ks} → {hyps} → (v : {R}) → result ≡ Some v → S {sa} ≡ Some v"]
        sig = ", ".join(f"p_{p}: {'&[i64]' if t == LIST else 'i64'}" for p, t in ps)
        clause = " ".join(f"p_{p}.now" if t == LIST else f"p_{p}" for p, t in ps)
        code = [f"#[partial]", f"pub fn {N}({sig}) -> Option<{RUST[self.ret]}>", f"    ensures {{ specs.IsPython {clause} result }}", "{"] + self.out + ["}"]
        inv = []
        if self.loops:
            nl = " ".join(f"now.p_{p}.now" for p in lists); ns = " ".join(f"now.p_{p}" for p, t in ps if t != LIST)
            h = " → ".join(f"Eq{k} {nl} {kn}" for k, _, _ in eqs)
            inv = [f"abbrev pub {N} {{𝓁}} : {N}-given {{𝓁, _}}", f"{N} = record {{"]
            for n, st in self.loops:
                inv.append(f"  l{n} = λ now. {ks} → {h} → L{n} {' '.join('now.' + y for _, y in st)} ≡ S {ns};")
            inv.append("}")
        spec += ["", "-- The entry that Python calls: true means the answer is in `out`.",
                 f"abbrev pub decoded : Bool → ℤ → Option {R}",
                 f"decoded ok out = cond ok (Some {'out' if self.ret == INT else '(ne out (pos 0))'}) None"]
        fin = ["*out = v;", "true"] if self.ret == INT else ["if v { *out = 1; return true; }", "*out = 0;", "true"]
        code += ["", "#[unsafe(no_mangle)]", "#[partial]", f'pub extern "C" fn provenpy_entry({sig}, out: &mut i64) -> bool',
                 f"    ensures {{ specs.IsPython {clause} (specs.decoded result out.new) }}", "{",
                 f"    let answer = {N}({', '.join('p_' + p for p, _ in ps)});", "    let Some(v) = answer else { return false; };"] + ["    " + x for x in fin] + ["}"]
        self.names = [k for k, _, _ in eqs]; self.kn = kn; self.hn = " ".join("h" + k for k in self.names)
        self.holes = {k: " ".join("_" for _ in ts) for k, ts, _ in eqs}
        self.start = " ".join(f"known.args.p_{p}" for p, t in ps if t != LIST)
        return "\n".join(code), "\n".join(spec), "\n".join(inv)

HELPERS = ["add", "sub", "mul", "py_mod", "py_div", "py_abs", "lt", "le", "eq", "ne", "py_max", "py_min", "len", "at", "put", "repeated"]
WORDS = "lt le eq ne nonzero py_mod py_div py_abs py_max py_min size has place item put repeated".split()

def proofs(t, crate, goals, entry, offset):
    """The answers, one per goal: every edge of the flow graph is "the last loop's equation, then rewriting"."""
    needs = [h + "-returns-goal" for h in t.helpers] + [f"{t.name}-{g}-goal" for g, _ in goals] + [f"provenpy_entry-{g}-goal" for g in entry]
    steps = ", ".join("Step" + k for k in t.names)
    o = ["from RattleGenerated.Prelude use ThisTarget, pos, ◌≡◌",
         "pub from Rattle.core.specs.Lemmas.Auto use with_elements as default_tactic",
         "from native.List use get_elem?-eq-get_or, replicate", "from std.Logic use inl, inr", "from std.Path use sym, ◌∙◌",
         "from Rattle.core.specs.Lemmas.Traits.Clone use equal_copies",
         "mod proofs ⦃this_target : ThisTarget⦄ where", f"from Rattle.{crate}.crate.needs use {', '.join(needs)}",
         f"from Rattle.{crate}.specs use {steps}, " + ", ".join(f"{w} as s_{w}" for w in WORDS)]
    special = {"at": "grind_qf (get_elem?-eq-get_or known.args.xs.now (pos 0) {n = known.k.result})",
               "repeated": "elim known.after-if-n-lt0.branch [\n  | inl way ↦ grind_qf way.value-is\n  | inr way ↦ grind_qf (way.value-is, equal_copies _ _ way.vec!from_elem.ensures.elements)\n  ]"}
    for h in t.helpers:
        o += ["", f"pub {h}-returns {{𝓁}} : {h}-returns-goal {{𝓁}}", "unfolding replicate " + " ".join("s_" + w for w in WORDS), f"{h}-returns known = {special.get(h, 'grind_qf')}"]
    for g, line in goals:
        m = t.region[line - offset - 1] if 0 <= line - offset - 1 < len(t.region) else None
        k = "S" if m is None else f"L{m}"
        fact = f"hS {t.start}".strip() if m is None else f"sym (known.l{m}.invariant {t.kn} {t.hn}) ∙ hL{m} {t.holes[k]}"
        extra = " v e" if g.startswith("returns") else ""
        o += ["", f"pub {t.name}-{g} {{𝓁}} : {t.name}-{g}-goal {{𝓁}}", f"unfolding Step{k}", f"{t.name}-{g} known = λ {t.kn} {t.hn}{extra}. grind_qf ({fact})"]
    for g in entry:
        o += ["", f"pub provenpy_entry-{g} {{𝓁}} : provenpy_entry-{g}-goal {{𝓁}}", "unfolding s_ne s_eq s_le",
              f"provenpy_entry-{g} known = λ {t.kn} {t.hn} v e. grind_qf (known.{t.name}-answer.ensures.value {t.kn} {t.hn} v)"]
    return "\n".join(o) + "\n"

def translate(src, name=None):
    """-> (translator, native code, specification, invariants), or Unsupported with the reason"""
    t = Translator(src, name); code, spec, inv = t.run(); return t, code, spec, inv
