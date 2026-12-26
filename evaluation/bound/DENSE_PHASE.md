# Many approaches in a few numbers

For every b ≥ 1 there are **2ᵇ prefixes and 2ᵇ suffixes** of dense
[Row](schedules.py) courses with the following properties.

* All splices have the same length O(b²), goal and join stone. They
  use only gaps 2 and 3 and heights 0 and 1. Every interior stone can
  individually be skipped on a feasible route.
* At full push every prefix reaches the join at the same time on
  the same schedule of visits by index. For a common baseline T,
  the optimum from spawn on prefix i and suffix j is **T + [i < j]**.
* A minimum-cost table reading the row once needs at least 2ᵇ states
  at this join. The [scan](dense_phase.py) certifies all those times
  in one pass with **O(b) bits**, a fixed number of growing integers.

The lower bound holds in either direction, including nondeterministic
tables with arbitrary real costs. Even the length, absolute coordinate,
goal and index can be given for free. If two diagonal optima use the
same state, swapping their tails preserves the sum of their costs, but
the crossed optima cost one more in total. For any fixed uniform error
ε < 1/2, a state can occur on at most 1/(1−2ε) diagonals by the
[cycle argument](ROW_PHASE.md). This gives 2^Ω(√n) states for n gaps.
It is a memory result about one-pass summaries under exact rational
motion. The distinctions become much smaller than binary64 rounding.
No such bound on Minecraft or on offline runtime follows.

## Why one schedule suffices at the baseline

Start with one level jump of length three. Call its target and each
subsequent intended target a marker. Use level advances 4 or 5 at
height zero, plus excursions consisting of a rise 4 and a drop 5.
Insert a low stone two blocks after each marker except the goal.
Every edge of the intended schedule after the opening skips that
intermediate stone.

Let there be 2m−1 gaps and p high markers, so T = 12m−p. No flight
can cross three gaps. That needs at least six blocks, so would have
to be a drop by the [speed bound](test_seams.py). The first two gaps
after a high sum to five, so three there cost at least seven blocks.

A walk of m+l flights must take 2l+1 single gaps. The single gaps
alternate in starting parity, beginning at an even index. All falls
without a jump start at a high marker, an odd index, and take one
gap. There are at most l such falls. Every rise pairs with a descent
and at most p pairs occur. A pair saves one tick compared to two
level jumps, plus nine if it uses a fall. Total time is therefore at
least T + 3l + running ticks. To meet T the sole single gap must be
the opening, since maximum push from rest covers less than 2.65
before touchdown, making even a four-block skip impossible.

Slower routes have considerable freedom. The [local test](test_dense_phase.py)
gives a transition from rest at center back to rest at the next center
for every single gap and every two-gap skip that occurs. It uses zero
to six runs, one jump, touchdown and sixteen runs. The exact forward
polygon includes the requested endpoint. These transitions concatenate.
The goal can stop at touchdown. Thus **any prescribed nonconsecutive
set of interior stones can be skipped**.

## Writing digits into maximum progress

Use the maximum-push identities from [the earlier comparison](ROW_PHASE.md).
At a checkpoint just before touchdown let u be speed minus the steady
flat speed, and w = x + H u where 0 < H < 7. A pair below is a rise
immediately followed by a drop.

    flat     u' = a u,        w' = w + L
    pair     u' = α u + β,    w' = w + C + Γ u

Here .19 < a < .20, 0 < α < .05, |β| < .0035, |Γ| < .25 and
.0008 < δ = Γβ < .0009. Two pairs with r flats between them add
**δ aʳ** on top of the nominal increments if the first starts at
u = 0. Put g = 2b + 12. After g flats we have |u| ≤ aᵍ, since
|u| ≤ 1 at every checkpoint. This replaces exact initialization.

Use 7b + 10 slots, each containing two pairs and 2g + 61 flats.
Within a slot either separate the pairs by r flats (2 ≤ r ≤ b+3)
or by at least g flats to write zero. Put at least g flats before
the first pair of each slot. Insert g more flats after the b prefix
slots and g at the end. Thus the join has a common nominal w and a
common marker after its last flat. The ordering inside each slot
does not affect the total nominal increments.

Approximate final x by the nominal w plus the sum of the intended
digits. Each pair contributes less than aᵍ error. For the second
of an active slot the error is Γ α aʳ times the first pair's input
u. The conversion back to x costs at most 7aᵍ. Hence

    |error| ≤ (14b + 27) aᵍ < .01 δ a^(b+3).

The ratio decreases after b = 1. No individual tiny error is
assumed to be zero.

Write i in b bits, most significant first. Use slots r = 2 through
b+1 to write its bits, one digit aʳ or zero per slot in units of δ.
In the suffix write the complementary bits of j. On the diagonal
this always adds Σ aʳ. Off the diagonal the change has the sign
of i−j and magnitude at least .75 a^(b+1), since the tail after
the first differing bit is at most a/(1−a) times that bit.

## Placing the threshold

The remaining 5(b+2) slots supply common calibration digits, zero
through five copies of each power a² through a^(b+3). Initially
treat them as zeros. Include their nominal increments. Add between
0 and 12,000 terminal flats so that the predicted diagonal position
plus .76 is below or equal to an integer goal by y < 4δa². The
largest circular gap among those multiples of L is smaller than
this interval by direct rational comparison.

Greedily approximate y/δ + 2a^(b+3) from below with the calibration
digits. The first digit is below five. Thereafter the residual before
a digit is less than the preceding power, so the next digit is at
most five since 1/a < 6. This puts the predicted diagonal margin
between δ a^(b+3) and twice that. The error bound preserves this
positive sign and every off-diagonal sign. Even the largest miss
is below .001. Full push maximizes position at every step, so a
negative margin proves T impossible. One .001 run at spawn then
full push adds at least .001 and less than .008 throughout, making
T+1 feasible once the other gates are checked.

## Every intermediate gate fits

Maintain a nominal position starting at W = w after the opening,
then adding L and C and ignoring every interaction. We have
2.24 < W < 2.25, 4.32 < L < 4.33 and 8.33 < C < 8.34.
After each ordinary flat use the nearest integer marker. Immediately
before a rise arrange a nominal fractional part in [.02,.62] and
use the floor. The rise and drop then advance 4 and 5. The nominal
residual after the drop is in [−.65,−.04].

To align the first pair in a slot, start with g flats and add zero
through 30 more. In an active slot the second pair requires membership
in the same interval translated by −C−rL modulo one. Two arcs of
length .60 intersect in total length at least .20, hence include an
arc of length at least .10. The largest circular gap for 31 multiples
of L is below .10. In an inactive slot align the second pair separately
after 2g+31 through 2g+61 flats counted from the slot start. Fill any
unused flats at the end.

The first flat reaches marker 7. All later flat gaps are integers
strictly between 3 and 6 by the nominal residual bounds. A drop
has at least one ordinary flat before the next alignment. The final
gap is five, since its desired residual is within .001 of −.76 and
the preceding residual within .50 of zero. Marker placement in either
half depends only on that half and common counts.

At any point after complete pairs or flats, the w error is below
.001 since there are at most seven copies of each power and
7δa²/(1−a) < .00032. The first flat has |u| below .062a,
and later flats only reduce it until the first pair. Every pair
starts with |u| < .001, ends below .0036 and is followed by at
least two flats before the next pair. Thus actual ordinary residuals
are below .59 in magnitude. The rise advances between 3.34 and 3.36
and the preceding residual differs from nominal by less than .008.
This keeps rise and drop residuals below .68 in magnitude. The
opening run still leaves room. At a rise even three moves from the
previous checkpoint advance less than two blocks, so the higher face
at 4−.84 is clear. All skipped stones are low. Final forward speed
is positive and below .33, so the last touchdown fits too.

## The scan

The scan reads stones, without the bit count or the encoding. It also
accepts a level opening of two and either order of the split of a
five-block marker gap. The baseline argument still applies. Compute
two affine trajectories, one under maximum push and one giving the
response to an opening run per unit push. Bound all four coordinates
outward by integers on a decimal grid. Intersect the allowable range
of one common fraction of all pushes over the gates. Also intersect
the allowable range of nonnegative opening pushes followed by maximum
thrust. For the last touchdown brake by min(v,.026). Accept a run only
if even the upper bound under maximum thrust without running falls
short at some checkpoint. Return no answer on uncertainty.

With b+16 decimal places the above family always resolves. Every speed
multiplier is below .3 and the distance coefficient below six, so
speed error stays below two grid units and position error increases
by at most 13 per flight. Fewer than 14,000 b² flights cost less than
.01 δ a^(b+3) in total position error, using a > .19. On winners
full push survives and on losers the .001 repair survives. This
takes O(b) bits and a linear number of arithmetic operations. The
cost of an operation grows with precision.

Run `PYTHONPATH=evaluation/bound python -m unittest test_dense_phase`
for the constants, skips, comparison with deadlines and direct replay
in Row, sixteen two-bit splices and a 64-bit test. Run
`python evaluation/bound/test_dense_phase.py` for b = 122. The
999,963 gaps reach block 2,160,685. At gap 141,301 at least 2¹²²
table states are necessary. With j = 2¹²¹+1 compare i = j and i = j−1.
At 24 places both scans abstained. At 138 places the scans certified
5,998,056 and 5,998,057 ticks in 3.18 and 3.13 seconds including
generating the stone streams. These are scheduling results in Row.
