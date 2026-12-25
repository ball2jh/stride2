# How much can one extra tick buy?

Use the horizontal disc model of [turns.py](turns.py). Start from rest.
Each tick adds a push to velocity, moves by the result, then applies drag.
Jump every nine moves. Allow one extra ground move **anywhere before a
launch**, including at the start, and optional whole-speed resets after
any move. The (radius, drag) pairs are (.32751, .546) on launch,
(.02611, .91) in air and (.13010, .546) on the extra move.
There is no clipping, rounding, test for support or change of flight time.
These results concern the model. In particular, they do not certify a
Minecraft route.

## A sharp state count near the fastest diagonal

Read one letter 2 or 3 per rise, adding that many blocks along **both**
axes. Check each coordinate within R = .80001 of the resulting center
one move before landing. An automaton must accept a specified family
of on-time words and may accept only words feasible with at most one
extra tick. Its transitions see just the letter, with no external position
or clock. Allow nondeterminism and a different automaton for each horizon N.
Require correctness at all lengths up to N.

**At least Ω(√N) states are necessary.** This holds even if only one
particular word per length must be accepted. For a larger, exponentially
branching family given below, O(√N) states also suffice. These are counts
of automaton states. For the stronger requirement of accepting **all**
on-time words see the [repeated merges](../../FINDINGS.md#even-an-extra-tick-and-the-exact-block-do-not-bound-memory).

**Distance.** Full pushes along the diagonal maximize (x + z)/2 by
monotonicity, even with resets allowed. Write sᵢ for either coordinate at
checkpoint i. The speed recurrence over a rise is affine with multiplier
b = .546 × .91⁸. Summing its geometric transient gives

    sᵢ = α i + c + d bⁱ⁻¹,     α = 2.41595051018458…,     d > 0.

The steady displacement along the diagonal is rational, so α is that
rational divided by √2. The first coordinate is between 1.34 and 1.35.
Subsequent gaps increase from above 2.14 towards α. Thus the integer
centers floor(sᵢ + R) give one legal word attaining the upper bound
simultaneously at all lengths.

Inserting a run changes the projected distance along the diagonal by

    [1 − (1 − .546) A] v + (1 + .546 A) .13010,

where v ≥ 0 is incoming speed on the maximizing path and A is the sum
of coasting coefficients from the launch to the last checked move.
Even the last launch has A > 3, and extending to infinitely many
rises gives A < 5.67. So the bonus in (x + z)/2 is less than .377.
For several runs remove the last one first and repeat. In particular
the maximum integer center after i ≥ 8 rises is below α i − .265
with one run, and at least floor(α i − .643) without it.

**Splicing.** Take an accepting path for the maximal word of length
L = floor(N/2). Score a word by the sum of its letters minus α times
its length. For any loop of q letters with sum p,

    |p − α q| ≥ C / q

for a fixed C > 0. Indeed α² = a/b' is rational, so the nonzero
integer |b' p² − a q²| is at least one. Divide by b'(p + α q).

With m states, each disjoint block of m letters contains a loop.
If one loop scores positively, repeat it floor((N−L)/q) extra times.
Otherwise delete one negative loop from each of floor((L−8)/m)
blocks. Both operations preserve acceptance. For m ≤ N/8 and large N
the score increases by Ω(N/m²). But the available increase is less
than 1.378 with a single run. More generally a total allowance of
t extra runs gives m = Ω(√(N/(1+t))). Even sublinear slack fails to
give a fixed state count.

[refute](spare.py) checks finite examples by bounding all loop lengths
directly. The upper column counts the live states of the monitor below,
including its start. Missing transitions reject.

| Horizon | L for the splice | Necessary states | Monitor states |
| ---: | ---: | ---: | ---: |
| 64 | 45 | 7 | 17 |
| 1,024 | 379 | 47 | 155 |
| 2,048 | 1,295 | 89 | 155 |
| 4,096 | 2,009 | 101 | 478 |
| 65,536 | 41,456 | 261 | 1,109 |
| 1,000,000 | 296,871 | 811 | 3,957 |

**When the rate is attainable.** Require acceptance of all words whose
centers xᵢ satisfy sᵢ − .22 ≤ xᵢ ≤ sᵢ + R. Every accepted word must
still work with one run. This corridor includes the maximal word. Its
width exceeds one, and any consecutive choices differ by 2 or 3.
A positive fraction of levels offer two choices by equidistribution of
irrational multiples modulo one (the exponentially decaying term leaves
every closed subinterval of the overlap available eventually).

Choose p/q within .05/N of α. One can take q = O(√N). Dirichlet's
approximation theorem gives 1 ≤ q ≤ M and |p−α q| ≤ 1/M, and the
same quadratic irrational bound forces q ≥ C M. Take M a sufficiently
large constant times √N. Track the integer q xᵢ − p i by adding
q times the letter minus p. After each letter keep only states in
[−1.72 q, −.36 q]. This is [corridor](spare.py).

To check the margins put yᵢ = α i − 1.44. From i = 2 onwards,
−.003 < sᵢ − yᵢ < .094. Thus all required xᵢ pass the test, including
the sole first letter 2, even allowing .05 error. Conversely, every
surviving xᵢ is within [−.33, 1.13] of yᵢ. Full diagonal flight with
one full initial run lies between yᵢ + .374 and yᵢ + .448 for i ≥ 2,
and covers 2 at the first checkpoint. The same controls work on every
accepted path. No upper bound for the entire feasible language follows.

The rate still works if the required lower face is sᵢ − R + η for any
fixed 0 < η < .5. Scale the initial run to add between η/4 and η/2
at every checkpoint (the full bonus increases from .289… to .376…).
Approximate sᵢ by p i/q + c to within η/16, by allowing η/32 each for
slope error over N rises and the decaying transient. Handle the first
O(log(1/η)) steps separately, using a finite prefix tree with the exact
required test. Thereafter widen both required faces about the approximate
sᵢ by η/16. Accepted points violate the original corridor by at most
η/8 and the scaled run covers them. Constants now depend on η.

## An arbitrary number of histories at a single merge

Switch to prescribed **points after landing**, as in
[arrivals.py](arrivals.py). For any N there are N two-jump prefixes from
rest meeting at a point, and N two-jump continuations. Prefix i followed
by continuation j fits in 36 ticks when i = j. When i ≠ j even 37 fail,
allowing independent steering every tick. The reason is that a ground
move can help cover distance but costs speed at a fixed endpoint.

For a jump and eight air moves use the [bend coefficients](bends.py).
Write A, B for carry and drag, d for displacement divided by A,
H for the sum of air h, Q for the sum of air q, M = .32751 + H.
Numerically A ≈ 4.214, B ≈ .257, H ≈ .182, Q ≈ .0931. For unit-disc
controls u and incoming speed v, with no reset,

    d = v + Σ h u,                 v' = B d + Σ q u.

The launch q is zero. A reset after launch leaves less than .15 exit
speed even with all remaining air moves. For any unit n, including
resets, d·n ≤ max(0,v·n) + M. If a run of displacement y precedes
the jump, replace d by d − y/A in the two equations. Whenever d·n > M,

    y·n ≥ (d·n − M)/(1/A + .546) > 0.

So without a subsequent reset the run reduces the exit cap B d·n + Q
by at least B (d·n − M)/(1 + .546 A).

**The four jumps.** Write x for the east unit vector, X = 1.05, r = .6.
Choose distinct unit vectors e within .2 of x. Use the two normalized
displacements X x − r e and r e. Take all air controls equal to e.
The required launch pushes are

    X x − (r + H) e,             (r − H − Q + B r) e − B X x.

Both fit. The exit velocity is (B r + Q) e. In any query direction n
from the same arc, the second chord has projection ≥ .92 r > M.
Thus among all branches only e = n can reach the support value
B r + Q in direction n, even with the extra run or resets.

For a supported exit v in direction n use two more chords

    d₃ = v + M n,                d₄ = B d₃ + (Q + M) n.

All pushes along n work. Without a run on jump three, reaching d₃
already requires the maximizing prefix. With a run there, the exit
cap drops strictly and d₄ cannot be reached. This is an identity
matrix of feasible combinations. Even a nondeterministic recognizer
seeing height and current location needs N distinct states at the
merge, since sharing a state would accept a cross combination.
A representation that inspects the future before pruning, or recomputes
the past on demand, is outside this bound.

Even revealing the goal in advance need not help. Append a fifth
jump. Write D for the sum of the lengths of d₃ and d₄ and V for
the fourth exit speed. Put the goal A (D + V) x beyond the merge.
The fifth jump needs a weighted push sum (D + V)(x − n), of length
at most .2 (D + V) < M. Scale every control to that vector divided
by M. The 45-tick matches survive, and a mismatch still fails within
46 ticks because it misses an earlier checkpoint.

**How precise must the landings be?** Take N ≥ 2 evenly spaced t in
[−.1,.1] and e(t) = (1−t², 2t)/(1+t²). The same separation holds
for squares of half-width .01/(N−1)² at every target. Multiply errors
by (N−1)². Each normalized chord changes by less than .007, leaving
the second projection above M and the third above .70. The loss on
a wrong branch, before those errors, scales to at least

    B r (N−1)² (1 − e(t)·e(s))
      = 2 B r (N−1)² (t−s)² / ((1+t²)(1+s²)) > .012.

A run on the third jump costs more than .012 in exit speed even
unscaled. Either loss beats the combined error .007 (1 + B) on two
successive chords. The [test](test_spare.py) also flies 33 matching
routes with rational pushes.

**Even the last K jumps can be identical in geometry.** Here is why
the preceding point need not reveal the branch either. Begin with the
whole closed arc of branches and use normals in its interior. Inductively suppose a smooth arc of unit
normals selects unique maximizing velocities v(m), each supplied by a
distinct original branch. Extend v to positive multiples of m by
homogeneity of degree zero. It is the gradient of the support function,
so Dv is symmetric positive semidefinite. The base arc above has this
property and its optima require no run.

Choose the current nominal normal m and a nonparallel new unit normal n,
alternating between two directions within .04 radians of east. Fix the
next common d by

    wⱼ = hⱼ m + qⱼ n,    uⱼ = wⱼ/|wⱼ|,    d = v(m) + Σ hⱼ uⱼ.

This maximizes n·v' for fixed d. Add m·(v + Σ h u − d) to the exit
score. Equality now requires the old maximizing branch and every
displayed control. At the nominal choices the east velocity stays
above .24 by induction, d projects above .74 east, and every uⱼ·n
exceeds .99. In particular d·n > .70. A run would lose more than
.01 Q from the cap, and a reset leaves less than .15. Both are
strictly inferior. These inequalities persist locally.

Vary n along its circle, solving for m with d fixed. Put
Pⱼ = (I − uⱼ uⱼᵀ)/|wⱼ|. The derivative in m of the right hand side
is Dv + Σ hⱼ² Pⱼ, positive definite because the headings are not
parallel. Thus m varies smoothly by the implicit function theorem.
Its direction must change. If ṁ = a m, differentiating gives

    0 = (Σ hⱼ qⱼ Pⱼ) (ṅ − a n).

Two air ticks have different h/q, so this matrix too is positive
definite, impossible for nonzero tangent ṅ. Shrink the arc to keep
the old direction injective. The resulting unique maximizing exit is
smooth and remembers that original branch. Iterate any finite number
of times, then select N normals and just their N required branches.
The two final queries still separate them. A common final jump target
after those queries exists locally by continuity, since the nominal
branch can coast to its own target with zero push. For each finite example,
compactness also permits sufficiently small positive boxes about the
points. No uniform box size is claimed.

The [tests](test_spare.py) check the numerical inequalities rationally
and propagate all monitor states through 128 rises. The asymptotic and
smoothness arguments above are mathematical arguments, outside the
machine-checked movement proofs.
