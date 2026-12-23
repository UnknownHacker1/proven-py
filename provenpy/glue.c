// Copyright 2026 Abdelrahman Teima, https://github.com/UnknownHacker1/proven-py
// SPDX-License-Identifier: Apache-2.0
// Python <-> native bridge, against CPython's stable ABI (no headers needed). Every type it doesn't know goes back to Python.
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
typedef struct object { ptrdiff_t refs; void *type; } O;
typedef struct { void *buf; O *obj; ptrdiff_t len, itemsize; int readonly, ndim; char *format; ptrdiff_t *shape, *strides, *suboffsets; void *internal; } Buffer;
typedef struct { const char *name; void *f; int flags; const char *doc; } Method;
extern O PyLong_Type, PyList_Type, _Py_TrueStruct, _Py_FalseStruct;
extern long long PyLong_AsLongLongAndOverflow(O *, int *);
extern O *PyLong_FromLongLong(long long), *PyList_GetItem(O *, ptrdiff_t), *PyCFunction_NewEx(Method *, O *, O *), *PyObject_GetAttrString(O *, const char *);
extern ptrdiff_t PyList_Size(O *);
extern int PyObject_GetBuffer(O *, Buffer *, int);
extern void PyBuffer_Release(Buffer *), PyErr_Clear(void), Py_IncRef(O *);
extern O *PyImport_ImportModule(const char *);

static _Bool (*entry)(/*DECL*/);
static O *miss; static void *array_type;

static inline int number(O *x, long long *v) {
    int over = 0;
    if (x->type != (void *)&PyLong_Type) return 0;          // a bool or a subclass of int isn't a plain int
#if PYMINOR >= 12 && PYMINOR <= 14                          // a small int holds its sign and one digit in place
    const struct { O head; size_t tag; unsigned digit; } *i = (const void *)x;
    if (i->tag < 16) { *v = (1 - (long long)(i->tag & 3)) * (long long)i->digit; return 1; }
#endif
    *v = PyLong_AsLongLongAndOverflow(x, &over);
    return !over;
}

struct block { const long long *p; size_t n; long long *owned; Buffer view; int viewed; };
static const long long nothing[1];

static __attribute__((unused)) void release(struct block *b) { if (b->viewed) PyBuffer_Release(&b->view); free(b->owned); }

static __attribute__((unused)) int unpack(O *x, struct block *b, int scanned) {
    b->owned = 0; b->viewed = 0; b->p = nothing; b->n = 0;
    if (x->type == (void *)&PyList_Type) {
        ptrdiff_t n = PyList_Size(x);
        if (n == 0) return 1;
        if (!scanned && n > 64) return 0;                   // copying it all to look at a few items would be slower
        if (!(b->owned = malloc(n * sizeof(long long)))) return 0;
        for (ptrdiff_t i = 0; i < n; i++)
            if (!number(PyList_GetItem(x, i), &b->owned[i])) { free(b->owned); return 0; }
        b->p = b->owned; b->n = n; return 1;
    }
    if (x->type == array_type) {                            // array('q'): its items are read in place
        if (PyObject_GetBuffer(x, &b->view, 4)) { PyErr_Clear(); return 0; }
        if (!b->view.format || strcmp(b->view.format, "q") || b->view.itemsize != 8) { PyBuffer_Release(&b->view); return 0; }
        b->viewed = 1; if (b->view.len) { b->p = b->view.buf; b->n = b->view.len / 8; } return 1;
    }
    return 0;
}

static O *call(O *self, O *const *args, ptrdiff_t n) {
    long long out = 0; _Bool ok = 0;
    if (n != NPARAMS) goto end;
    {
/*CONVERT*/
    ok = entry(/*CALL*/);
/*RELEASE*/
    }
end:
    if (!ok) { Py_IncRef(miss); return miss; }
    if (BOOL) { O *r = out ? &_Py_TrueStruct : &_Py_FalseStruct; Py_IncRef(r); return r; }
    return PyLong_FromLongLong(out);
}

static Method method = {"proven", 0, 0x80, "a proved native function"};
O *make(void *f, O *sentinel) {
    O *m = PyImport_ImportModule("array"); array_type = PyObject_GetAttrString(m, "array");
    entry = f; miss = sentinel; Py_IncRef(miss); method.f = (void *)call;
    return PyCFunction_NewEx(&method, 0, 0);
}
