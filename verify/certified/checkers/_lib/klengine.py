"""Exact Knill-Laflamme / error-detection checker for qubit codes given by explicit vectors (standard library only).

Submission (JSON): {"vectors": [ {"<bitstring of length n>": ["<re>", "<im>"], ...}, ... ]}
  Each vector lists its non-zero amplitudes; an amplitude is a pair of exact rationals written as integer or
  `p/q` strings. The vectors need not be normalized or orthogonal; they must be linearly independent. Their span is
  the code space C with projector P.
For every Pauli E of weight 1 .. dist-1 the checker verifies, exactly, that P E P = c_E P, which is equivalent to
<psi_a|E|psi_b> = c_E <psi_a|psi_b> for all a, b (psi independent). Independence is checked by an exact
positive-definiteness test of the Gram matrix over the Gaussian rationals. No floating point is used.

Exit: 0 and a last line "accept..." ; 1 and a last line "reject: reason". Anything else (a crash) is an error.
Local test override (never used by the runner): check.py --params n,min_k,max_k,dist FILE"""
import itertools
import json
import os
import re
import sys
from fractions import Fraction
from math import gcd

NUM = re.compile(r"-?[0-9]{1,300}(/[0-9]{1,300})?")
MAX_BYTES = 8 * 2**20


class Reject(Exception):
    pass


def num(s):
    if not isinstance(s, str) or not NUM.fullmatch(s):
        raise Reject("amplitudes must be strings like \"3\" or \"-1/2\"")
    f = Fraction(s)  # a zero denominator raises ZeroDivisionError, handled by the caller
    return f


def load(path, n, min_k, max_k):
    if os.path.getsize(path) > MAX_BYTES:
        raise Reject("submission file larger than 8 MB")
    try:
        data = json.load(open(path, encoding="utf-8"))
        vecs = data["vectors"]
        if not isinstance(vecs, list) or not all(isinstance(v, dict) for v in vecs):
            raise TypeError
    except (OSError, ValueError, KeyError, TypeError):
        raise Reject("unreadable submission (expected {\"vectors\": [ {bitstring: [re, im]} ... ]})")
    if not min_k <= len(vecs) <= max_k:
        raise Reject(f"need {min_k} <= number of vectors <= {max_k}, got {len(vecs)}")
    parsed, den = [], 1
    for v in vecs:
        w = {}
        if not v or len(v) > 2 ** n:
            raise Reject("a vector is empty or has too many entries")
        for key, val in v.items():
            if not (isinstance(key, str) and len(key) == n and set(key) <= {"0", "1"}):
                raise Reject(f"basis labels must be bit strings of length {n}")
            if not (isinstance(val, list) and len(val) == 2):
                raise Reject("each amplitude is a pair [re, im]")
            try:
                re_, im_ = num(val[0]), num(val[1])
            except ZeroDivisionError:
                raise Reject("zero denominator")
            for q in (re_, im_):
                den = den * q.denominator // gcd(den, q.denominator)
            w[int(key, 2)] = (re_, im_)
        parsed.append(w)
    # scale to Gaussian integers: conditions are homogeneous, so a common factor changes nothing
    return [{x: (int(a * den), int(b * den)) for x, (a, b) in w.items() if a or b} for w in parsed]


def cmul(p, q):
    return (p[0] * q[0] - p[1] * q[1], p[0] * q[1] + p[1] * q[0])


def inner(psi_a, psi_b, mask=0, phase=None):
    """<psi_a| E |psi_b> with E|x> = phase(x) |x ^ mask>; phase(x) is a power of i (0..3)."""
    re_, im_ = 0, 0
    for x, (c, d) in psi_b.items():
        t = psi_a.get(x ^ mask)
        if t is None:
            continue
        # conj(t) * (c + d i) * i^k
        a, b = t[0] * c + t[1] * d, t[0] * d - t[1] * c
        k = phase(x) if phase else 0
        if k == 1:
            a, b = -b, a
        elif k == 2:
            a, b = -a, -b
        elif k == 3:
            a, b = b, -a
        re_ += a
        im_ += b
    return (re_, im_)


def gram_is_positive_definite(G):
    """Exact test for a Hermitian Gaussian-integer matrix: all pivots of the LDL^H elimination are > 0."""
    K = len(G)
    A = [[(Fraction(G[i][j][0]), Fraction(G[i][j][1])) for j in range(K)] for i in range(K)]
    for k in range(K):
        d = A[k][k][0]
        if d <= 0 or A[k][k][1] != 0:
            return False
        for i in range(k + 1, K):
            aik = A[i][k]
            for j in range(k + 1, K):
                ajk = A[j][k]
                # A[i][j] -= A[i][k] * conj(A[j][k]) / d
                pr = aik[0] * ajk[0] + aik[1] * ajk[1]
                pi = aik[1] * ajk[0] - aik[0] * ajk[1]
                A[i][j] = (A[i][j][0] - pr / d, A[i][j][1] - pi / d)
    return True


def paulis(n, max_weight):
    """Yield (mask, phase function, label) for every Pauli of weight 1..max_weight."""
    for w in range(1, max_weight + 1):
        for sites in itertools.combinations(range(n), w):
            for kinds in itertools.product("XYZ", repeat=w):
                mask, zbits, ybits = 0, 0, 0
                for s, t in zip(sites, kinds):
                    bit = 1 << (n - 1 - s)
                    if t in "XY":
                        mask |= bit
                    if t in "ZY":
                        zbits |= bit
                    if t == "Y":
                        ybits |= bit
                ny = bin(ybits).count("1")
                # Z|x> = (-1)^bit |x>, X flips, Y = i X Z so Y|x> = i (-1)^bit |x ^ 1>
                phase = (lambda x, zb=zbits, ny=ny: (ny + 2 * (bin(x & zb).count("1") & 1)) % 4)
                yield mask, phase, "".join(f"{t}{s}" for s, t in zip(sites, kinds))


def verify(vecs, n, dist):
    K = len(vecs)
    G = [[inner(vecs[a], vecs[b]) for b in range(K)] for a in range(K)]
    for a in range(K):
        for b in range(a):
            if G[a][b] != (G[b][a][0], -G[b][a][1]):
                raise RuntimeError("internal error: Gram matrix not Hermitian")
    if not gram_is_positive_definite(G):
        raise Reject("the vectors are linearly dependent (Gram matrix is not positive definite)")
    g00 = G[0][0][0]  # > 0
    count = 0
    for mask, phase, label in paulis(n, dist - 1):
        M = [[inner(vecs[a], vecs[b], mask, phase) for b in range(K)] for a in range(K)]
        m00 = M[0][0]
        for a in range(K):
            for b in range(K):
                # M[a][b] = c G[a][b] with c = M[0][0] / G[0][0]  <=>  M[a][b] * G00 == M00 * G[a][b]
                if (M[a][b][0] * g00, M[a][b][1] * g00) != cmul(m00, G[a][b]):
                    raise Reject(f"Knill-Laflamme condition fails for the error {label} (entry {a},{b})")
        count += 1
    return count


def main(target, argv):
    n, min_k, max_k, dist = target["n"], target["min_k"], target["max_k"], target["dist"]
    args = argv[1:]
    if args and args[0] == "--params":   # local tests only; the runner passes just the file
        n, min_k, max_k, dist = map(int, args[1].split(","))
        args = args[2:]
    if len(args) != 1:
        print("usage: check.py [--params n,min_k,max_k,dist] FILE")
        return 2
    try:
        vecs = load(args[0], n, min_k, max_k)
        count = verify(vecs, n, dist)
    except Reject as e:
        print(f"reject: {e}")
        return 1
    print(f"accept: {len(vecs)} independent vectors on {n} qubits; Knill-Laflamme holds exactly for all {count} Paulis of weight 1..{dist - 1}")
    return 0
