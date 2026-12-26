# One extra tick defeats every fixed table

Take the [one-axis Row model](schedules.py), with its actual rational
constants, spawn at rest, gaps 3, 4 or 5 and heights 0 or 1. For **every**
N there are N prefixes and N suffixes, all joins at height 0, for which
the exact optimum on prefix i followed by suffix j is

    time(i,j) = jump time of prefix i + jump time of suffix j + [i < j].

Every splice is feasible. Jump time counts 9 per rise, 12 per flat and
14 per drop. The [test](test_row_phase.py) includes sixteen small examples,
all level, with 7 to 63 gaps. They give this matrix of extra ticks.

    0 1 1 1
    0 0 1 1
    0 0 0 1
    0 0 0 0

Consider a finite weighted automaton reading one (gap, height) at a time,
in either direction. Allow arbitrary real edge costs, initial and final
costs and a minimum over paths. If diagonal optima i and j use the same
state at the join, exchange their suffixes. Total cost is unchanged, but
the two crossed optima together cost one more. Impossible. The table
therefore needs at least N states. This includes deterministic tables
like [Prices](transducer.py).

Even a uniform error bound ε < 1/2 tick is impossible. If m diagonal
paths share a state, cycle their suffixes in increasing index order.
All but the last crossed optimum cost one extra tick. The errors on
the m diagonals and m crossed entries would have to absorb that
increase, so m − 1 ≤ 2mε. For a fixed number of states we can force
arbitrarily large m by increasing N.

The example uses only two schedules, with exactly the same decision
everywhere after spawn. A finite weighted table for the general alphabet
cannot capture even the *time* of that decision. A program can carry
continuous position and speed instead. This is no lower bound on the
time of general algorithms, and the argument relies on exact real
motion in Row. Binary floating point in Minecraft changes the problem.

## Why maximum thrust decides the last tick

Start with two level gaps 3 and 4. Repeat blocks consisting of one rise,
one drop and n ≥ 1 flats. Use 3 or 4 on a rise and 4 or 5 elsewhere.
Each neighboring pair of gaps totals at least 7, beyond the six-block
limit on one flight in Row. No fall can reach a drop. From the last
supported position through the pre-landing gate there are only five
moves, including the departure. Even 5(.33 + .13) + 2(.76) < 4.
The [.33 speed cap](test_schedules.py) holds before touchdown and
through every run or fall.

Thus every route needs every jump. Without runs each update is

    x' = x + v + push,       v' = drag × (v + push).

All coefficients are nonnegative. Taking maximum push at each move
maximizes all positions simultaneously, even ignoring gates. If that
trajectory falls short of the goal one move before touchdown, every
route costs at least one extra tick. The construction arranges that the
other gates fit and that one small run repairs every such miss.

## Unbounded periods from a decaying error

Measure from just before one touchdown to just before the next. Write
the maximum-push map of a flat as

    v' = a v + b,      x' = x + c v + d.

Put f = b/(1−a), h = c/(1−a), u = v−f and w = x+h u. Then

    flat                u' = a u,       w' = w + L
    rise then drop      u' = α u + β,   w' = w + C + Γ u.

The rational checks give 0 < a < .2, 0 < α < .05 and Γβ > 0.
At steady speed a block of one pair and n flats starts with
u = aⁿβ/(1−αaⁿ). Its advance in x equals its advance in w,

    Dₙ = nL + C + Γβ aⁿ/(1−αaⁿ).

The last term is strictly positive and tends to zero. In lowest terms
write Dₙ = p/q. The first two terms have a common fixed denominator B
independent of n. Hence the last term is at least 1/(Bq). The denominators
q grow without bound, at least exponentially in n. This is where mixed
heights matter. A flat alone has a fixed rational cycle length, albeit
with denominator 201628676887959282600147850.

## Cutting and rejoining real approaches

Choose n so q ≥ 10000 N and fix D = Dₙ. Let Xₘ be the unrestricted
maximum position after the two opening jumps and m blocks, one move
before landing. The block contracts speed differences by ρ = α aⁿ.
If the initial speed and position after the two jumps are v₀ and x₀,
the block's stationary speed is v* and its position coefficient is c*,
summing the geometric series gives

    Xₘ = K + mD + eₘ,     K = x₀ + c*(v₀−v*)/(1−ρ),
    eₘ = (x₀−K)ρᵐ,        vₘ = v* + (v₀−v*)ρᵐ.

The same formulas work for a block consisting of just one flat.
All these pre-landing speeds are in [.27, .31], ρ < .2, and
c* ≤ 1/(1−.91) by the drag bound. Thus for m ≥ q both |eₘ| and
|vₘ−v*| are below 1/(10q).

For i from 0 through N−1, choose q ≤ mᵢ < 2q so the fractional part
rᵢ of K + mᵢD is in [4i/q, (4i+1)/q). This is possible because p and q
are coprime. The prefix ends on the stone at floor(K + mᵢD). It is
also the nearest integer to X at this point. Its local residual is
rᵢ + eₘᵢ.

Choose 1 ≤ sⱼ ≤ q such that the fractional part of rⱼ + sⱼD + .76
is in [1/q, 2/q). Suffix j has sⱼ blocks. Its goal, relative to the
cut stone, is Gⱼ = floor(rⱼ + sⱼD + .76). The maximum trajectory's
margin past the required near edge on splice (i,j) is exactly

    rᵢ + sⱼD + .76 − Gⱼ + e_(mᵢ+sⱼ).

This is positive for i ≥ j and negative for i < j. Its magnitude is
below .001. The [generator](test_row_phase.py) finds the indices by
modular inversion without building the enormous rows.

These examples use at most M = 2 + 3q(n+2) gaps. Taking N = floor(q/10000)
and using n = O(log q) gives **Ω(M/log M) states** along an unbounded
sequence of length limits M. Even the all-level version with a single
flat per block already requires at least 2⁷⁴ states when those long
rows are allowed.

## Checking all the intermediate gates

Place the intermediate stones nearest to the maximum-push positions,
except that a drop is capped at five blocks. Build each prefix this way
and build suffix j after prefix j. Keep those same relative suffix
stones on all the other prefixes. Use the specified goal for the last
stone.

* The first two pre-landing positions lie in (2.64, 2.65) and
  (6.64, 6.65). The speed is now in [.27, .31]. Each subsequent
  flight preserves this speed interval at its end. Testing both
  endpoints gives advances in (3.25, 3.44) on a rise, (4.83, 5.06)
  on a drop and (4.20, 4.42) on a flat.
* On the reference trajectories, rounding gives a gap of 3 or 4
  on a rise and 4 or 5 on a flat. A drop might round to 6.
  Capping at 5 leaves a residual below .56 instead of .50, and
  the next flat restores the .50 bound. At the final flat the
  desired residual is between −.76 and −.759. Its gap is an integer
  strictly between 4 and 6, hence 5.
* On a crossed suffix, the initial residual change is below .001 and
  the initial speed change below 2/(10q). Even accumulating that
  speed error forever with drag .91 gives less than .01 total change
  in position. On a losing splice, add one run pushing .02 at spawn.
  It adds at least .02 and at most .02(1 + .546/(1−.91)) < .142 to
  each later position. The final miss disappears. All earlier
  pre-landing errors stay below .56 + .01 + .142 < .76.
* Before each rise the preceding stone has at most .50 reference
  residual. Even starting .50 + .01 + .142 ahead with speed .33,
  touchdown, launch and one more air push together stay short of
  3 − .84. This checks the near-face gate. No stones are skipped.
  The final touchdown adds a positive displacement below .356,
  keeping the player over the goal.

The small flat examples in the test use a .03 opening run on misses
and check every gate directly. Their margins need not be as tiny as in
the general construction. Separately, the [deadline solver](deadlines.py)
gave the same optimum on all sixteen splices, ranging from 85 to 756
ticks.

## One four-block jump erases the comparison

Insert one level jump of length four at the join, translating the suffix.
The lower bound increases by twelve, since all stones remain compulsory.
Now **every entry meets that bound**. This concerns this construction only.

The last flat of each long prefix puts speed in [.287, .296], with
position within .001 of center. From all four corners of this box the
inserted jump can reach position .18 ahead of its stone at speed .275
just before touchdown. The [rational check](test_seams.py) propagates
each corner through the moves. By convexity the whole box can reach
that same point. Follow suffix j at maximum push and compare with its
reference approach from prefix j. We begin [.179, .181] ahead, at most
.021 slower. The first two drags are .91 and .546. Even if every later
drag were .91, the loss of position would be bounded by

    .021 (1 + .91 + .91 × .546 / (1 − .91)) < .157.

The lead therefore stays between .022 and .181. That covers the final
miss, leaves all earlier residuals below .56 + .181 < .76 in magnitude
and keeps the final touchdown over the stone. The near-face test above
still passes with .181 in place of .01 + .142. The four short examples
use a separate common arrival (.42, .28). The test checks that point
against each prefix and each suffix directly.

This eliminates the penalty for a particular family of approaches.
A [stronger local criterion](../../FINDINGS.md#when-can-we-forget-the-approach)
works for arbitrary surrounding rows under explicit clearance conditions.
