# How much of a route can a failed jump rule out?

On a level course, put two choices three blocks ahead, one straight and
one four blocks to the side. Rejoin three blocks further on. Repeat 169
times, offering the side lane first. **Seven short failures rule out all
but one of the 2¹⁶⁹ schedules.** The survivors after learning the same
rules on just 32 forks also number one on the long course.

The [search](fragments.py) runs shortest path on the graph of landing
windows, initially ignoring horizontal motion. Try the whole cheapest
schedule with the [coupled solver](coupled.py). If its steering fails,
look for a short stretch that explains the failure. Forbid that stretch
everywhere on the graph, including translated copies. Repeat. A graph
state carries just the longest suffix of the walk that starts a known
forbidden pattern, using Aho–Corasick. No position or velocity grid is
needed. With S matcher states, a pass has at most S times the graph's
sites and edges. Positive tick costs allow cycles. Parallel timings,
different box sizes and intermediate gates work the same way.

A route requires a checked witness. An exclusion requires a checked
inequality. At unit strength every solution found is cheapest in the
model, since no exclusion can discard a feasible schedule. With ε extra
strength allowed for the witness, its time is at most the optimum at
unit strength, whenever that optimum exists. There is no approximation
of tick count here. The model uses real-valued horizontal pushes inside
discs, fixed drags, a fixed start at rest, and axis-aligned windows.
It omits rounding, collisions, unscheduled resets and the choice of
actual keys. Every necessary checkpoint has to be on the graph.

## A certificate that survives a different approach

Use the [bend notation](../../FINDINGS.md#only-two-turns-feel-each-push)
A, B, h, q. Leg i goes from box i−1 to box i, with center displacement
Δᵢ and destination half-widths rᵢ. Price each bend by a two-vector pᵢ.
Set missing prices and widths to zero. Write

    dᵢ = (pᵢ − Bᵢ pᵢ₊₁)/Aᵢ
    N = Σ Δᵢ·dᵢ − Σ rᵢ·|dᵢ − dᵢ₊₁|
    D = Σᵢ Σⱼ ‖hᵢⱼ pᵢ + qᵢⱼ pᵢ₊₁‖.

Absolute value is coordinatewise and the norm is Euclidean. N minimizes
the score over the boxes, D maximizes it over unit pushes. The box sum
includes the **source** of the first leg, with d₀ = 0. From rest,
N > D excludes. With arbitrary incoming velocity v the left side
would have an extra −v·p₁. Thus when p₁ = 0 the exclusion works with
**any** approach. Record the ticks, displacements and endpoint widths
of each leg. Only a nonzero first price requires a start marker.

Zeroing all prices outside [a,b] leaves only legs a−1 through b, or
1 through b for a = 1. An interior cut therefore needs just one extra
leg and the width at its source. This is why the same rule can be used
after an unrelated history. It also explains why a failed opening
jump need not rule out coming back to exactly that point after backing
up. The [cyclic test](test_fragments.py) needs two running moves for
that reason.

Each term involves at most three consecutive prices. By inclusion and
exclusion, the score of a restriction to [a,b] is a sum of single-price
terms, adjacent-pair corrections and adjacent-triple corrections inside
that span. For length at least two this is a prefix sum at the end minus
a prefix sum at the start. A monotone deque finds a shortest positive
span in linear time after the tick sums. The code sorts the candidates
to collect several short, disjoint exclusions. It rescales and checks
each proposal with rational arithmetic and upward-rounded norms.

## Why short failures suffice with slack

This also bounds the memory needed **before** seeing the course. Let
Vᵢ = Σⱼ qᵢⱼ and Fᵢ be the independent push strength from
[the bend construction](bends.py). Fᵢ > 0 and D ≥ Σ Fᵢ ‖pᵢ‖, since
each leg can deliver Fᵢ along its own price and zero to the following
bend. Let Rᵢ = ‖rᵢ‖. For all possible consecutive legs take a bound

    C ≥ 2 (Vᵢ₋₁ + Rᵢ/Aᵢ + Rᵢ₋₂ Bᵢ₋₁/Aᵢ₋₁) / Fᵢ.

Omit nonexistent terms. If a path needs strength greater than 1+C/w,
**it has a unit-strength exclusion on at most w+1 consecutive legs**.
The landing points in different local tests can vary freely.

To see this, take a separating price with N > (1+C/w)D, which exists
by convex separation of the two compact sets in bend space. Restrict
the prices to every interval of w indices, including intervals overhanging
the ends, and sum the resulting scores N−D. Linear terms count w times.
For each push the two neighboring prices are separated at one cut,
so the excess norm is at most 2qᵢⱼ ‖pᵢ₊₁‖ by the triangle inequality.

At box i the width penalty is a weighted absolute value of x+y+z,
with x = pᵢ/Aᵢ, z = Bᵢ₊₁ pᵢ₊₂/Aᵢ₊₁ and y proportional to pᵢ₊₁.
For w ≥ 2 the two cuts split off x and z respectively. The excess
penalty is at most 2Rᵢ(‖x‖+‖z‖). The same bound holds for w = 1 by
the triangle inequality. Summing both losses gives at most CD. Thus
the sum of restricted scores is at least w(N−D)−CD > 0. At least one
restriction excludes.

For a fixed alphabet of K distinct local flights and ε > 0, take
w = ⌈C/ε⌉, at least one. Remembering the last w letters suffices for
a shortest-path pass with exact local feasibility tests. Equivalently,
learn only needed exclusions from violating global prices. This bound
can be exponential in 1/ε, but is independent of course length. The
ordinary level jumps below have C < 1.656. The worst-case guarantee
is much looser than the observed exclusions.

The order 1/w is necessary for this local test. Use single ticks with
zero drag and unit push. Center box i at i(1+1/w) on one axis with
half-width one. Every interval of w ticks fits, including the opening
from the origin. After 2w ticks even the nearest point requires average
push 1+1/(2w). No fixed length suffices at zero slack.

The numerical implementation can return inconclusive near equality.
It can fall back to checking an entire price sequence if a short cut
fails numerical verification. The finite-memory guarantee above assumes
exact solves and exact restriction. At zero slack even termination on an
unreachable cyclic graph is not guaranteed.

## Checks

Run `OPENBLAS_NUM_THREADS=1 PYTHONPATH=evaluation/bound python -m unittest
test_fragments` for the small cases. Run
`python evaluation/bound/test_fragments.py` for the full comparisons.
With `//evaluation/plan` built, pass an output directory to refit the
selected schedules to keys using [the existing generator](test_sections.py).

Use the [section courses](../../FINDINGS.md#pricing-a-section-in-two-horizontal-dimensions)
with the same increasing-x graph, before-touchdown boxes and 12-tick
level jumps including final touchdown. The velocity cap of .30 follows
directly from the tick recurrence. From rest the first checkpoint speed
is below .231 and .30 maps below .294 on each later jump. The final
zero-push landing stays within .70 per axis.

* On 32 columns with wandering centers, seeds 0–63, the 369-sample
  grid found 204 ticks on 29 and 216 on 35. Continuous windows gave
  **204 on all 64**. Two opening exclusions per course sufficed on
  63. Seed 41 used six exclusions of lengths 1, 1, 9, 5, 3, 2.
  Passing the learned patterns from seed to seed, 56 courses needed
  no new exclusion.
* On the 169 forks above, the seven exclusions had lengths 1, 3, 3,
  4, 7, 4 and 3. The unique survivor took 4,056 ticks. Counting paths
  in the product graph checks uniqueness independently of the solver.
* Minecraft 26.4.1 matched the refitted keys for all 65 routes over
  17,112 ticks. This checks the route witnesses separately. The time
  bounds and exclusions apply only to the prescribed horizontal model.
