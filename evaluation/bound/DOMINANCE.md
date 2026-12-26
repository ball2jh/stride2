# Which arrivals can share every ending through the next stone?

One arrival farther back can replace another, even when **both
positions and both velocities differ**. The next stone matters. In the
[test](test_dominance.py) both players jump from rest to (1,1). After
touchdown A can take over every flight B could make to (4,4), reproducing
its exact position and velocity one move before touchdown. The rest of
B's inputs can stay unchanged. But only B can jump west to (−2,1).

Use the [free horizontal model](FREEPATHS.md). Fix the next flight's
timing, positive drags and push discs. Between now and the gate there
are no other constraints. In particular there are no intermediate
collisions, rounding, resets or fixed key strengths. To discard B for
time minimization require a replacement that arrives no later **on each
outgoing edge and timing**. Different edges can use different replacements.
This is an offline result. It does not license dropping players in Minecraft.

## A test on one axis

Orient the axis so the next gate requires position at least g. Write
position and velocity at the end as

    p + a v + Σ cᵢ uᵢ,     b v + Σ tᵢ cᵢ uᵢ.

Here p,v are the incoming state, a,b the carry and drag, uᵢ the signed
component of a unit-disc control and cᵢ > 0 the displacement from a
full push. Speed per unit displacement tᵢ strictly increases with time.
Indeed the ratio of displacement to speed for a push is the sum of
reciprocal drag products from successive moves through the end, starting
with the push's own move. Each later push loses the first term.

For the old state B let L = g − p_B − a v_B be the displacement required
from pushes. For its proposed replacement A let D = p_A + a v_A − p_B − a v_B
and E = b(v_A − v_B). We need to remove D displacement and E speed.
An unchanged axis always works. Otherwise test 0 < D ≤ 2L ≤ 2Σ cᵢ.
Let F(s) be the speed from spending s displacement at the earliest
possible moves, filling to capacities cᵢ. Let G(s) spend it latest first.

    2 [G(L) − G(L − D/2)] ≤ E ≤ 2 [F(L) − F(L − D/2)].

Apply this independently on both changed axes. The [code](dominance.py)
stores cumulative sums once per timing. Each comparison takes O(log n)
for n moves. Recovering the amended inputs takes O(n).

## Why two extreme allocations suffice

Any winning B word has at least L positive displacement. Reserve exactly
L of it. Each reserved unit allows removing up to two units, by reversing
part or all of the original push component. Its absolute value can only
shrink. Corrections on both axes therefore respect the **same** push disc.

To remove D displacement with the least speed loss, use the earliest D/2
units of the reserve and reverse them. Even if the entire reserve was as
late as possible, this costs only the left side of the inequality. To see
the ordering, at any move at least L minus the total capacity of all
later moves must already have been reserved. The latest fill attains this
lower bound whenever it is positive. Thus each unit in chronological order
has rate at most its rate in the latest fill. Likewise, reversing the last
D/2 units loses at least the right side by comparison with the earliest
fill. Interpolate the two corrections to remove E exactly.

For a single halfspace gate with L ≤ Σ cᵢ, this is **necessary too** if
each axis component may only shrink in absolute value. All-full forward
pushes exclude D < 0 and force E = 0 at D = 0. With L ≤ 0 zero pushes
allow no change. Otherwise take the earliest or latest fill of exactly
L as B's word, all other components zero. These words hit the gate
exactly. Neither can lose more than 2L displacement. One witnesses each
extreme speed bound. A bounded footprint can exclude these witnesses,
and more general corrections can redistribute thrust between axes.

## How much survives?

Run `python evaluation/bound/test_dominance.py`. From rest jump to a
level stone two blocks east. Keep positions within .76 of its center
before and after touchdown. Intersect the exact reachable polygon with
positions at multiples of .05 and speeds at multiples of .01 from −.30
to .30, with zero sideways movement. This gives 505 actual model states
at the same tick. For a level jump three blocks farther east, 449 reach
the next near face. In decreasing order of coasting position, keep a
state unless a retained state can replace it. **101 remain**. For a
four-block gap **204 reduce to 21**. All subsequent sideways steering
remains available. These counts concern the sampled arrivals and one
specified edge, with no claim of minimality.

The two-axis example checks a particular transfer with rational pushes.
A separate three-move test compares the inequalities with the supporting
lines of the full correction polygon for 3,360 choices of gate and state.
