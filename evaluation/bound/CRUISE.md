# Sprinting through a graph with one price per stone

Start at rest on the center of the origin on static ordinary full stone
cubes. The [controller](cruise.py) takes any walk of at most a million
edges in the graph below and emits a sprint jump on **every** departure.
It never runs up, stops, releases sprint, waits on a stone or needs a
free choice of thrust strength. It needs the next jump by the tick of
touchdown. Later choices can still change. Normal game height limits
apply, with no border interference.

* Use the [free displacement set](FREEPATHS.md). Keep every nonzero
  level displacement and every height-changing one with at least one
  horizontal component of magnitude two or more. This gives 548 jumps
  with rises of one and drops as far as seven.
* For an edge from (x,y,z) to (a,b,c), expand the horizontal bounding
  rectangle of their centers by one block on every side. Require no
  third stone in that rectangle from layer min(y,b)+1 through y+4.
  Both endpoints themselves are allowed.
* Charge the nominal flight time from 9 through 21 ticks. The shortest
  walk in this graph is an upper bound in the game. Other movements,
  including skipping stones or reaching the goal by overlap earlier,
  may be faster. The clearance test is sufficient.

Thus Dijkstra needs one price per stone. On flat ground every ordered
pair of the 44 jumps works, even an immediate reversal. The search uses
O(V log V) time and O(V) space for V cubes with ordinary hash lookups.
Its masks and alphabet have constant size. After compilation the input
generator takes linear time and bounded working space. A path that
fails this particular graph still needs the general planner.

## What the compiler checks

Measure motion one tick before touchdown. Each jump starts with the
previous touchdown move, except at spawn. Leave one last air move for
the end. The [621-letter proof](FREEPATHS.md) supplies useful endpoint
proposals for the longest jumps. Most shorter jumps use a position
lag roughly five times their speed. This cancels much of the coasting
displacement on the next flight. The compiler uses 496 position and
velocity templates across orientations, plus spawn. One template per
displacement need not work. On a rise it tries several, guided by
the signs of the preceding velocity.

Rotate or reflect the next displacement into the first octant. For
every incoming template, each of 91 destination types, and each of
four choices of correction signs, fit a list of actual headings.
This is a batched least-squares problem on four endpoint residuals.
Solve a four-by-four system per iteration and limit the change to
one radian. Only the check **after quantization** matters. Every entry
must pass or compilation fails. This checks 180,908 input sequences.

The launch uses forward, sprint and jump. Every other move uses forward,
left and sprint. The latter gives a .026 air push to within a few last
bits. The check uses the individual constants and order of additions
in [Stride](../../engine/src/rules.rt). Every yaw emitted is an integer
multiple of 360/65536 represented exactly by binary32. The exhaustive
symmetry check verifies the yaw lookup, and that the launch direction
and the diagonal air impulse transform exactly under all eight signed
permutations. This handles the actual shift by 45 degrees for two keys.
There is no appeal to rotational invariance of rounded *positions*.
The [anchor tests](test_anchor.py) check the sine table on all 65,536
indices. As elsewhere the game argument assumes the tick model, with
independent vanilla replay as a separate test.

## Why rounding does not open the chain

Let p,v be the predicted position and velocity errors from a template,
in one axis. A word calibrated from exactly the template has errors
d,e at its end relative to the chosen next template. Predict

    p' = p + A v + d       v' = B v + e

where B is the product of the drags, and A is the sum of all prefix
products including one and excluding B. Every word has A < 8 and B < .29.
The check requires |e| < .00002. Choose the word whose d is opposite
the sign of p and within .00025 of magnitude .0015. This preserves
|v| ≤ .00003 and |p| ≤ .002, since .29 × .00003 + .00002 < .00003
and the net correction toward zero lies between .00101 and .00199.

The following bounds are per coordinate. First suppose no move differs
from free motion except for the intended vertical contacts. The maximum
horizontal speeds and impulses are below one. Each push addition and
drag multiply costs less than 1e−15 in binary64, including reference
rounding. Over at most 21 moves, 1e−12 covers velocity error per word.
Since B < .29, replay and prediction stay within 2e−12 in velocity
regardless of length. A further 1e−10 per word covers the local
displacement arithmetic, including carrying that velocity error,
the rounded reference positions and the calculation of A and B.

Position is different. The absolute coordinates can be as large as
five million plus a few blocks. Below 2²³, each position addition costs
at most 2⁻³¹. Even allowing 21 such additions per word plus 1e−10
gives less than 1e−8 per word. **These errors accumulate.** The bound
is .01 blocks after a million jumps. Including the predicted error
and intra-word differences leaves less than .013 total deviation from
any reference position along a flight. Velocity deviation within a
word is at most .000031 per coordinate.

Now consider the first move that could invalidate that assumption.

* Each reference exit speed has norm above .00306 and each component
  has magnitude above .000045. This rules out the .003 reset, tiny
  component snaps and suppression of short moves, including on landing.
  At spawn we already start at rest. No horizontal hit can change
  sprint. Air moves release jump before the next launch.
* Each actual horizontal coordinate stays within the source-destination
  interval enlarged by 1.16 + .013. A cube two columns outside has a
  full .80 plus clearance to its center. The whole axis-ordered sweep
  fits this rectangle. Vertical checks at every legal base height put
  feet below y+2.26 and the head below y+5. Third cubes allowed by the
  mask can only supply the intended floor.
* On a rise, the first two moves stay more than .83 from the target
  center on the major axis in the reference. On a drop, from move 11
  until just before landing the same separation holds from the old
  center. Even subtracting .013 clears both faces. The vertical move
  resolves first on move 3 of a rise and move 12 of a drop.
* Prelanding offsets are at most .76 in each axis in every template.
  Position plus speed is within .70. With errors and an air push
  under .027 both the prelanding and post-landing footprints fit.
  The last touchdown can therefore use a fixed eastward air push.

This proves composition under the stated tick assumptions. The
compiler is independent of the planner's search and the short-route
interface still limits the number of controls per replay.

## Reproduction

With NumPy, SciPy and `//evaluation/plan` built, run
`python evaluation/bound/test_cruise.py DIRECTORY --replay` with a fresh
output directory. The [test](test_cruise.py) writes 16 level routes
covering all 1,936 ordered pairs by splitting an Euler circuit. It
writes 28 mixed-height routes with east, west, north and south progress.
Together these use every one of the 548 displacements. Minecraft 26.4.1
matched all 44 traces, 67,692 ticks.

For seed 713 a million jumps ended at (2185863,118,1342). Compilation
took 9.53 seconds, then emitting all 10,690,665 inputs took 6.65 seconds.
Stride replayed all of them in 56.26 seconds. Each of 5,406 batches
carries forward the full player in absolute coordinates. The benchmark
advances at least two blocks east on every jump, so stones beyond a
batch cannot affect its sweeps. The largest discrepancy in predicted
prelanding coordinates was below .000000093 blocks.
