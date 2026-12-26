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

## When no amount of waiting helps

Now require support for running. There are diagonal rows of N posts on
**just two heights** where Ω(N) states are needed at one shared post,
even with unlimited extra time. The posts have a fixed positive size
and lie on a fixed grid. Each row moves just two posts of a common
template.

Read the posts once in order. Accept every row admitting consecutive
forward jumps from rest without runs. Reject any row nobody can finish,
however long they take. The checker may guess nondeterministically and
know its index, post, goal and total length. This concerns the number
of states, hence only Ω(log N) bits. An offline solver with the whole
row, or even a checker storing a real number, is outside this bound.

**Rules.** Keep the disc pushes, drags and optional resets from the top
of this page. A post centered at (p,p) supports both coordinates within
R = .33126 of p, modeling a sixteenth-wide post with the same padding
as the earlier stone boxes. Centers are multiples of h = 1/16 relative
to the start. Heights alternate 0, 1, 0, … . Check support just before
touchdown and also after moving on the final touchdown. Start grounded
at the origin. Allow the following moves.

* A jump up, level or down takes 9, 12 or 14 moves, including the air
  move on touchdown. One may immediately launch again, even over void.
  Allow jumps to any post, including the same or earlier posts.
* Allow any number of ground runs. A run needs at least one endpoint
  over the supporting post. It may be the last move before launch.
  Also allow running off a high post to a low one with up to five air
  moves before the next support check.

As in the [schedule model](schedules.py), ignore clipping, steps,
rounding and other timings. These are abstract contacts. The argument
does not show that Minecraft permits or forbids the same crossings.

**Why a run loses ground.** Measure speed along the unit diagonal,
but position by the average of the two coordinates. For a low-to-high
leg count the air move on the low post, launch, then seven air moves.
The high-to-low leg similarly has twelve air moves after launch. At
full power the pair sends incoming speed v to W + Bv with B < .042.
Start it at V = W/(1−B). The steady speeds just before touchdown are
.2889229… low and .3008702… high. The corresponding gains in position
are β = 2.363917… up and α−β down, where α = 5.910173537792… .

These speeds also bound the speed **norm** at each kind of checkpoint.
Here and below the [rational test](test_posts.py) checks the constants.

* Touchdown leaves at most .30. A run then moves less than .431 and
  leaves less than .235. Further runs preserve these caps. Launches
  between opposite heights thus respect the steady caps by monotonicity.
  A fall after a run leaves less than .25 before touchdown.
* A launch can be at most .431 outside the footprint. A jump back to
  the same post thus has displacement of norm below
  2√2 R + .431 < 1.4 from launch to checkpoint. For a backward jump
  the **forward component** is also below 1.4. The [bend
  identity](bends.py) gives exit velocity equal to displacement times
  drag divided by carry, plus the sum of the remaining weighted pushes.
  Inserting 1.4 and maximizing each term gives less than .19 in all
  three timings. A reset after launch leaves less than .19 even with
  all remaining air pushes.
* No jump can skip even one post. In the rows below, centers two
  apart differ by at least 4.4375 on each axis. Even 13 moves from
  launch to checkpoint cover less than 4.8 along the diagonal.
  Adding 1.4 still falls short.
  A fall covers less than 1.4 after the run, too little even for one
  forward drop, whose centers differ by over 3 per axis.

This proves the caps inductively, starting from rest. In particular
there is no jump to a different post at the same height.

Compare immediate launch from a steady checkpoint with **any positive
number of runs** there. Let t, u be the maximum touchdown displacement
and outgoing speed along the unit diagonal. Put y = u + .13010. The
last run can end at most y ahead of the far support edge, with speed
at most .546 y. If C is the displacement per unit incoming speed
from launch to the next checkpoint, the loss against immediate launch
from that edge, in average position, is at least

    (t − y + C (u − .546 y)) / √2 > .092.

This holds for either height. Arriving by a backward or same-post
jump, or by falling, also loses more than .092 on the next forward
jump even without running, by substituting .25 for the steady speed.
A run can help from farther back on the post. The key is how little
room the construction leaves ahead of the required trajectory.

**Two movable posts.** Number each pair by its ending low post i.
Use reference positions

    low i      ℓᵢ = α i − 1.53
    high i     ℓᵢ₋₁ + β.

Put the first four centers at (20, 71, 108, 165) / 16 respectively.
Thereafter at reference x use center ceilₕ(x + .029 − R), rounding
up to the grid. Its far edge is between x + .029 and x + .0915.
Use ceilₕ(x + .10) instead at the final low post.

Choose a span L, a meeting low post M and finish at M + L. For each
chosen index i with 9 ≤ i < M < i + L, move two low posts.

1. At i put the center at pᵢ = ceilₕ(ℓᵢ − R). Its far edge is
   ℓᵢ + sᵢ. Use only phases 0 ≤ sᵢ < .028.
2. At i + L put the center at pᵢ + floorₕ(2R + αL). Its near edge
   is ℓᵢ₊ₗ + sᵢ − g, where g is the remainder of 2R + αL modulo h.

Choose phases separated by more than g. **A prefix of smaller phase
cannot pass a test of larger phase.** At the first moved post the
position is at most reference plus its phase. Take the last visit
there before first reaching the test post. Each subsequent forward
jump preserves that bound by the steady speed caps. If there were
runs, measure instead from the far edge. Its advantage is under .0915
and the run loses over .092. Returning to an intermediate post might
also put the player that far ahead, but the low return speed again
erases the advantage by the next forward checkpoint. Equivalently,
induct over the last visits to successive posts before the test.
The higher test's near edge is out of reach.

**All equal or easier tests fit.** Use full diagonal pushes except on the very
first launch. Changing that fraction from .89 to .93 varies the limiting
intercept of low positions from below −1.54 to above −1.50. Indeed, if
the pair moves D + Av along the unit diagonal, the excess of low
position over its asymptote at pair two is

    A (V − v₂) / ((1−B) √2),

where v₂ is the speed there. This positive error is below .003 and
shrinks by B per pair. From the third high post on the error at either
height is below .0009. The first four footprints fit throughout.
Choose intercept −1.53 + sᵢ − g/2 for small positive g and take i
large enough that the error at i is below g/2. This passes the test
for **any** phase no larger than sᵢ. The near edge is at most sᵢ − g
ahead of reference and the far edge is at least 2R − g ahead.
Both the earlier moved post and all ordinary posts fit, and the last
footprint still fits after the touchdown move. All such routes take
23(M+L) ticks, the minimum since no forward skip or run-off works.

If two accepting paths share a state at M, combining the smaller
phase prefix and larger phase suffix accepts an impossible row.
Thus every phase needs a distinct state there. Conversely on this
family, carrying just the rank of the first phase and comparing it
with the second decides feasibility exactly. The number of states at
the meeting is sharp. The lower bound holds even with a long common
neighborhood around M.

**Scaling.** α is a nonzero rational divided by √2. The [diagonal
spacing argument](../../FINDINGS.md#even-an-extra-tick-and-the-exact-block-do-not-bound-memory)
applied to α/h gives minimum separation Ω(1/k) and largest gap O(1/k)
for any k consecutive residues. Take L between k and 2k with
0 < g = O(1/k) by approaching zero from above. Also g = Ω(1/k)
by clearing the fixed rational denominator of 2R/h. Set M = 2L
and use indices between 5L/4 and 7L/4. There are Ω(k) phases in
[0,.028). Keep every mth phase in sorted order for a sufficiently large
constant m to get the required separation. The transient is exponentially
smaller than g and both changed posts are at least L/4 pairs from M.

For finite examples [test_posts.py](test_posts.py) uses M = L + 8
and rounds 1/√2 down to 15 decimal places for placing posts. It
bounds the accumulated slope error, checks separation and flies each
matching row with rational pushes, enclosing drag truncation at
every checkpoint. L = 102 gives 47 states on 424 jumps. L = 317
gives **143 states on 1,284 jumps**, meeting after jump 650. The
smallest excluded splice misses by over .00005 per axis on average.
