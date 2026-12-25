# When can we keep every arrival as arcs?

Use the [landing circles](../../FINDINGS.md#how-many-arrivals-need-to-survive)
from rest. Prescribe horizontal points **after** landing, with a choice of
at most b points per level. Each leg is a launch and eight air moves, with
one common full-strength air heading. The launch has an independent heading.
Use real arithmetic and the [turn radii](separate.py). Ignore collisions,
support, resets, rounding and key restrictions.

Write d for a leg's displacement divided by carry A. With air heading f,
incoming speed v and drag product B, its launch and exit speed are

    d − v − H f,                 B d + Q f.

Here H and Q are the sums of the air coefficients from [bends.py](bends.py).
They are about .18201 and .09312. The launch radius R is .32751.

On an edge between two points the **exact** set of f is the least set of
directions we can retain if we must answer every possible next point.
Indeed, for any reachable f ask for the next normalized displacement

    B d + (Q + R + H) f.

Equality in the triangle inequality requires that very f. This argument
uses arbitrary coordinates for the query. It works for both a launch disc
and its rim. No assumption that the rest of a route reuses the same inputs
is necessary.

## A disc needs at most two arcs per triple of points

Fix three successive points. Subtract B times the first normalized
displacement from the second and rotate this difference to D ≥ 0 on the
real axis. If e was the old air heading, the possible new headings f obey

    |D − Q e − H f| ≤ R.

Each e supplies one closed arc, possibly empty, a point or the whole
circle. **All nonempty arcs supplied by e in the upper semicircle share
a point**, even if earlier branches left arbitrary gaps in e. Reflect for
the lower semicircle. Only R² ≥ H² + Q² is needed, which also works for
twelve-move level jumps.

* For D ≤ H choose H f with horizontal coordinate D and nonpositive
  vertical coordinate. The squared distance is at most H² − D² + Q².
* For H ≤ D ≤ H + R − Q take f = 1.
* Beyond H + R + Q nothing fits. In the remaining range let e₀ be the
  upper heading with |D − Q e₀| = H + R. Only headings from 1 to e₀
  can work. Take f = (D − Q e₀)/(H + R). Then

      w = D − H f = (R D + H Q e₀)/(H + R).

  Its direction lies between 1 and e₀, so the farthest Q e is at
  an endpoint. At e₀ the distance is R. At 1 the squared distance
  differs from R² by 2 Q (1 − Re e₀)(H Q − R D)/(H + R) ≤ 0.

Two arcs can be necessary on just two jumps. Choose first normalized
displacement −√(R²−H²), allowing exactly Re e ≤ 0. Choose D equal to
√((H+R)²−Q²), requiring Re e ≥ 0. Only e = ±i survive, each leaving
a different singleton f.

Thus each final edge carries at most 2b arcs, independent of depth.
Linear dependence on b is necessary. Set the first two normalized
displacements to 1.05 − d and d, so they end at a common point. Set the
third to T = .6 B + Q + H + R. For b different unit e close enough to
east, use d = (T − (Q + H + R)e)/B. The first two jumps can both use
air heading e. At e = 1 their launch lengths are .45 − H and
.6 − .45 B − Q − H, strictly inside the disc, so continuity suffices.
The third jump forces both the second and third headings to equal e
by saturation. This leaves b isolated speeds on the same final edge.

Even the total of O(b³) arcs per layer is sharp for an explicit list
per edge. Move T slightly west. All b flights now have strict launch
slack since each e points partly east. Their output sets remain in
disjoint neighborhoods of the b headings for sufficiently small changes.
Otherwise by compactness a sequence of flights approaching the original
points would give a different heading there. Now replace each of the
last two points with b sufficiently close copies. All b² edges carry
at least b separate pieces. This uses freely placed points.

## A fixed launch needs exponentially many points

Require launch length exactly R. Aim two blocks east on **every** rise.
After n rises exactly 2ⁿ different speeds arrive. Each incoming speed
has two choices and no two branches ever meet.

Put d = 2/A, D = (1−B)d. The first heading has cosine
x₀ = (d² + H² − R²)/(2 d H) ≈ .875 and either sign of sine.
For successive heading cosines x and y, let s = 1 for matching signs of
sine and −1 otherwise. The squared launch length minus R² is

    F = D² + Q² + H² − R² − 2 D (Q x + H y)
        + 2 Q H (x y + s √((1−x²)(1−y²))).

Take I = [−.16, .73]. For y in I the derivative in y is negative.
Indeed, the derivative of the parenthesized dot product has magnitude
at most 1/√(1−y²) by Cauchy–Schwarz, and D √(1−.73²) > max(Q,H).
Likewise F decreases in x for x in I. The [rational checks](test_arcs.py)
give the following signs by squaring, with signs of the operands retained.

* At x₀ and at both ends of I, for either s, F is positive at y = −.16
  and negative at y = .73.
* At both ends of I, F at y = .29 has the sign of s.

Thus from the first jump onward each step has a root in I for each sign.
These exhaust the two possible circle intersections. Once x is in I,
the new y tells us s by which side of .29 it lies on. For fixed s and y
there is only one old x, and the new sine sign recovers the old one.
On the second jump the old x was already known and the two choices of s
cannot produce the same y. This proves the count.

**Integer queries already separate eight speeds.** After three such rises,
try these lists of further offsets and their reflections across the x axis.

    (1,−2) (2,1)
    (0,−1) (0,2) (0,3)
    (2,−2) (2,1) (−1,2)
    (−1,−1) (−1,0) (0,2) (0,3)

Each list works from exactly one speed, all eight different. Even
replacing **every** target by a square of half-width .0001 leaves
eight disjoint speed sets and the same matching. Each normalized
displacement changes by less than η = .0003/A. The test encloses each
speed in a rational ball, adding η to the incoming uncertainty for the
launch calculation. It either excludes the jump by distance or brackets
both solutions by opposite signs at rational unit headings, allowing
for the entire uncertainty. Rotating by ±2 atan(t) changes a unit
heading by at most 2t, so a radius of 2 Q t + B η covers each exit.
The two resulting balls are checked disjoint, as are all eight balls
at the third rise. Floating angles only suggest brackets.

This lower bound counts individual arrivals or connected pieces of their
exact set. A formula can still describe them implicitly, and a planner
that knows the ending can choose which branches to explore.

## Even a narrow band restores a depth-independent bound

Allow launch lengths from R to R + δ, δ > 0. A fixed e whose launch
length sweeps through both thresholds contributes arcs of angular length
at least δ/H, since the length changes at rate at most H. At most
2π H/δ components of the union contain any of those arcs. Each other
nonempty contribution is governed by just the upper or just the lower
threshold. The upper gives at most two more components as before.

For the lower threshold |D − Q e − H f| ≥ R, take f = −1 when
D ≥ R − H + Q. Below R − H − Q nothing works. In between take the
upper e₀ with |D − Q e₀| = R − H. Eligible upper headings now range
from e₀ to −1. Use f = −(D − Q e₀)/(R − H). Then

    w = D − H f = (R D − H Q e₀)/(R − H).

The direction of −w lies between e₀ and −1, so the nearest Q e is
at an endpoint. At e₀ the distance is R. At −1 the squared distance
differs from R² by 2 Q (1 + Re e₀)(R D − H Q)/(R − H) ≥ 0, since
these nine-move coefficients satisfy R (R − H − Q) > H Q.
Reflection again covers the other half. Thus at most 4 + 2π H/δ arcs
per triple suffice. The same argument works with R replaced throughout
this section by any lower radius r ≥ .327, since r (r − H − Q) > H Q
still holds. Thus even a 0.1% reduction allowed **below** the original
radius, with no increase above it, gives a depth-independent bound.
Actual keys need not offer any such band.

## Computing the sets

For a disc [arcs.py](arcs.py) needs just a constant number of binary
searches in the sorted incoming arcs per triple. Split each semicircle
of e where |D − Q e| equals R ± H, separating empty, partial and full
coverage. On a partial piece lift the output arcs to real angle intervals
containing the shared point at a fixed angle. These endpoints are
continuous since a proper arc has a unique such lift.

An endpoint can turn around only where |D − Q e − H f| = R is stationary
in e with f held fixed. There D − H f = (Q ± R)e. Cut at these angles
too by solving |D − (Q ± R)e| = H. Each equation has at most two
solutions for D > 0. At D = 0 the arcs just rotate with e. Between
cuts both endpoints are monotone. The first and last available e on
each closed piece therefore supply its entire union, since their arcs
overlap. Include the cuts themselves whenever available. Sorting and
merging the results takes **O(b³ log(2b)) work per level** including
the searches, counting real operations.

For general launch ranges project one input arc at a time. For fixed f
the required launch lengths over that arc form an interval. At a change
of feasibility an extremum meets a threshold. The extremizing e is an
endpoint or parallel to D − H f, so a constant number of circle
intersections partitions the output circle. Test between cuts and at
the cuts, then merge. For either algorithm keep the layers to recover
a prefix backwards from any final heading. At each step intersect the
allowed old headings with the previous arcs.

The implementation uses floating point, including a tolerance of 10⁻¹²
at boundaries. The geometric bounds are mathematical arguments.
Run `python -m unittest discover -s evaluation/bound -p test_arcs.py`
for the exact inequalities and finite examples, numerical comparison
with exhaustive enumeration and tick-by-tick reconstruction in this model.
Run `python evaluation/bound/test_arcs.py` for the 72 branching climbs.
