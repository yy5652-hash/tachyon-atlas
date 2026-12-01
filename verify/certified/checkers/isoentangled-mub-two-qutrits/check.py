#!/usr/bin/env python3
"""Frozen checker for `isoentangled-mub-two-qutrits` (existence side only): ten explicit orthonormal bases of
C^3 (x) C^3, pairwise mutually unbiased, with all 90 vectors sharing one entanglement spectrum. Exact arithmetic in the
cyclotomic field Q(zeta_n) (standard library only). See FORMAT.md. Run through verify/run_checker.py.
Exit: 0 and a last line "accept..." ; 1 and a last line "reject: reason". Anything else (a crash) is a runner error.
Local test override (never used by the runner): check.py --num-bases N FILE"""
import json
import os
import re
import sys
from fractions import Fraction
from math import lcm

VERSION = "1.0.0"
NUM_BASES = 10
D = 3                      # each qutrit
DIM = D * D                # 9 vectors per basis, 9 amplitudes per vector
MAX_BYTES = 8 * 2**20
MAX_ORDER = 60
MAX_DEGREE = 16            # phi(n) <= 16 keeps the exact arithmetic within the runner's time limit
NUM = re.compile(r"-?[0-9]{1,200}(/[0-9]{1,200})?")


class Reject(Exception):
    pass


class Missing(Exception):
    """The submission file cannot be read: a runner error, never a verdict."""


def polymul(a, b):
    r = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                r[i + j] += x * y
    return r


def polydivmod(a, b):
    """Exact division of integer polynomials (coefficient lists, lowest degree first); b is monic."""
    a, q = list(a), [0] * max(1, len(a) - len(b) + 1)
    for i in range(len(a) - len(b), -1, -1):
        c = a[i + len(b) - 1]
        q[i] = c
        for j, y in enumerate(b):
            a[i + j] -= c * y
    return q, a[: len(b) - 1]


def cyclotomic(n):
    """Coefficients of the n-th cyclotomic polynomial (lowest degree first)."""
    p = [-1] + [0] * (n - 1) + [1]
    for d in range(1, n):
        if n % d == 0:
            p, rem = polydivmod(p, cyclotomic(d))
            assert not any(rem)
    return p


class Field:
    """Q(zeta_n) in the power basis 1, zeta, ..., zeta^(phi-1). Elements of the arithmetic are tuples of Python ints
    (the submission's amplitudes are scaled by one common denominator before any arithmetic)."""

    def __init__(self, n):
        self.n = n
        self.phi_poly = cyclotomic(n)
        self.deg = len(self.phi_poly) - 1
        if self.deg > MAX_DEGREE:
            raise Reject(f"order {n} has degree {self.deg} > {MAX_DEGREE} (not supported)")
        self.zero = (0,) * self.deg
        # powers[k] = zeta^k reduced, for k in 0..n-1
        self.powers = []
        cur = [0] * self.deg
        cur[0] = 1
        for _ in range(n):
            self.powers.append(tuple(cur))
            top = cur[-1]
            nxt = [0] + cur[:-1]
            if top:
                for i in range(self.deg):
                    nxt[i] -= top * self.phi_poly[i]
            cur = nxt

    def rat(self, q):
        v = [0] * self.deg
        v[0] = q
        return tuple(v)

    def add(self, a, b):
        return tuple(x + y for x, y in zip(a, b))

    def sub(self, a, b):
        return tuple(x - y for x, y in zip(a, b))

    def mul(self, a, b):
        d = self.deg
        prod = [0] * (2 * d - 1)
        for i, x in enumerate(a):
            if x:
                for j, y in enumerate(b):
                    if y:
                        prod[i + j] += x * y
        # reduce degrees >= deg using zeta^deg = -sum phi_poly[i] zeta^i
        for k in range(len(prod) - 1, d - 1, -1):
            c = prod[k]
            if c:
                prod[k] = 0
                for i in range(d):
                    prod[k - d + i] -= c * self.phi_poly[i]
        return tuple(prod[:d])

    def conj(self, a):
        out = [0] * self.deg
        for k, c in enumerate(a):
            if c:
                pw = self.powers[(-k) % self.n]
                for i in range(self.deg):
                    out[i] += c * pw[i]
        return tuple(out)

    def from_terms(self, terms):
        """Exact element as a tuple of Fractions (before scaling)."""
        v = [Fraction(0)] * self.deg
        for e, c in terms:
            pw = self.powers[e % self.n]
            for i in range(self.deg):
                v[i] += c * pw[i]
        return tuple(v)


def num(s):
    if not isinstance(s, str) or not NUM.fullmatch(s):
        raise Reject("rational coefficients must be strings like \"3\" or \"-1/2\"")
    return Fraction(s)  # a zero denominator raises ZeroDivisionError, handled by the caller


def load(path, nb):
    try:
        if os.path.getsize(path) > MAX_BYTES:
            raise Reject("submission file larger than 8 MB")
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        n = data["order"]
        bases = data["bases"]
    except OSError:
        raise Missing("cannot read the submission file")
    except (ValueError, KeyError, TypeError, RecursionError, MemoryError):
        raise Reject("unreadable submission (expected {\"order\": n, \"bases\": [...]})")
    if not (isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= MAX_ORDER):
        raise Reject(f"order must be an integer in 1..{MAX_ORDER}")
    F = Field(n)
    if not (isinstance(bases, list) and len(bases) == nb):
        raise Reject(f"need exactly {nb} bases")
    out = []
    for B in bases:
        if not (isinstance(B, list) and len(B) == DIM):
            raise Reject(f"each basis needs exactly {DIM} vectors")
        vs = []
        for v in B:
            if not (isinstance(v, list) and len(v) == DIM):
                raise Reject(f"each vector needs exactly {DIM} amplitudes (index 3a+b, a: first qutrit)")
            amps = []
            for amp in v:
                if not (isinstance(amp, list) and len(amp) <= 4 * n):
                    raise Reject("an amplitude is a list of [exponent, rational] pairs")
                terms = []
                for t in amp:
                    if not (isinstance(t, list) and len(t) == 2 and isinstance(t[0], int) and not isinstance(t[0], bool)
                            and abs(t[0]) <= 10**6):
                        raise Reject("an amplitude term is [exponent, rational]")
                    terms.append((t[0], num(t[1])))
                amps.append(F.from_terms(terms))
            vs.append(amps)
        out.append(vs)
    # scale every amplitude by one common denominator D: integer arithmetic from here on
    den = 1
    for B in out:
        for v in B:
            for amp in v:
                for c in amp:
                    den = lcm(den, c.denominator)
    scaled = [[[tuple(int(c * den) for c in amp) for amp in v] for v in B] for B in out]
    return F, scaled, den


def inner(F, cu, v):
    """<u|v> with conjugate-linear first argument; `cu` is the entrywise conjugate of u."""
    s = F.zero
    for x, y in zip(cu, v):
        s = F.add(s, F.mul(x, y))
    return s


def spectrum_invariants(F, u):
    """(e2, e3): sum of principal 2x2 minors and determinant of rho = M M^dagger, M[a][b] = u[3a+b] (computed on the
    common-denominator-scaled amplitudes, so every vector is scaled identically); with tr rho = <u|u> = 1 (checked
    separately) they fix the characteristic polynomial, hence the spectrum."""
    M = [[u[D * a + b] for b in range(D)] for a in range(D)]
    rho = [[F.zero] * D for _ in range(D)]
    for i in range(D):
        for j in range(D):
            s = F.zero
            for b in range(D):
                s = F.add(s, F.mul(M[i][b], F.conj(M[j][b])))
            rho[i][j] = s
    e2 = F.zero
    for i in range(D):
        for j in range(i + 1, D):
            e2 = F.add(e2, F.sub(F.mul(rho[i][i], rho[j][j]), F.mul(rho[i][j], rho[j][i])))
    det = F.zero
    for perm, sign in (((0, 1, 2), 1), ((1, 2, 0), 1), ((2, 0, 1), 1), ((0, 2, 1), -1), ((2, 1, 0), -1), ((1, 0, 2), -1)):
        t = F.mul(F.mul(rho[0][perm[0]], rho[1][perm[1]]), rho[2][perm[2]])
        det = F.add(det, t) if sign == 1 else F.sub(det, t)
    return e2, det


def verify(F, bases, den):
    one, d4 = F.rat(den * den), F.rat(den ** 4)
    conjs = [[[F.conj(x) for x in u] for u in B] for B in bases]
    for bi, B in enumerate(bases):
        for i in range(DIM):
            for j in range(i, DIM):
                ip = inner(F, conjs[bi][i], B[j])
                if ip != (one if i == j else F.zero):
                    raise Reject(f"basis {bi} is not orthonormal (vectors {i}, {j})")
    for a in range(len(bases)):
        for b in range(a + 1, len(bases)):
            for i in range(DIM):
                for j in range(DIM):
                    z = inner(F, conjs[a][i], bases[b][j])
                    if F.mul(F.mul(z, F.conj(z)), F.rat(DIM)) != d4:
                        raise Reject(f"bases {a} and {b} are not unbiased (vectors {i}, {j}: |overlap|^2 != 1/9)")
    ref = None
    for bi, B in enumerate(bases):
        for i, u in enumerate(B):
            inv = spectrum_invariants(F, u)
            if ref is None:
                ref = inv
            elif inv != ref:
                raise Reject(f"entanglement spectrum of vector {i} of basis {bi} differs from that of vector 0 of basis 0")
    return len(bases) * DIM


def main(argv):
    nb, args = NUM_BASES, argv[1:]
    if args and args[0] == "--num-bases":   # local tests only; the runner passes just the file
        nb, args = int(args[1]), args[2:]
    if len(args) != 1:
        print("usage: check.py [--num-bases N] FILE")
        return 2
    try:
        F, bases, den = load(args[0], nb)
        count = verify(F, bases, den)
    except Reject as e:
        print(f"reject: {e}")
        return 1
    except ZeroDivisionError:
        print("reject: zero denominator")
        return 1
    except Missing as e:
        print(f"error: {e}")
        return 2
    print(f"accept: {len(bases)} orthonormal, pairwise unbiased bases of C^3 x C^3 in Q(zeta_{F.n}); "
          f"all {count} vectors share one entanglement spectrum (exact)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
