# Returning to the exact starting state without a wall

The [controller](anchor.py) can make a stone a reusable start in the
binary64 game. It spends ticks to do it. A route to the stone can then
be joined to any route from that exact standing start in the same
static world. It works even when a one-bit difference in the starting
position would spoil the next route.

On ordinary dry full cubes, look for a stone surrounded by air at its
own height and with clear headroom. The scanner uses the 3 × 3 square
centered on the stone, on that layer and two above. For the exact
alignment below only the clear central part of the stone matters.
Assume normal game heights, horizontal coordinates inside ±30 million,
no border interference and the movement rules of Stride for 26.4.1.

**Contract.** Start grounded on such a stone, at its top height with the
normal downward velocity from gravity. Require both offsets from center
at most .799999 in magnitude and horizontal speed at most .395. This
includes moving toward or away from the corner. Allow either sprint state,
a previous hit, standing or crouching and a pending jump, with ordinary
dry memory. The [reset](anchor.py) reaches the exact block center within
**99 ticks**. End standing with zero horizontal speed and the same flags,
memory and vertical speed as at spawn. This is a calculation with an
argument about the tick. Check the final state on replay before joining.

## Capturing an outward landing

Take five braking moves. On each one hold back and sneak, which cancels
sprint. Sneak shortens moves immediately. It slows the push a tick later.
Choose three headings 15 degrees apart within one 90-degree quadrant,
covering the direction of the incoming velocity. Thus each push is
within 30.01 degrees of opposite the velocity, including table and angle
rounding. Its length is about .098 on an ordinary first step and .0294 on
slow steps. All three pushes see the same prior state.

**At least one choice stays within .799999 on both axes.** Here is the
reason for the extra millionth.

* Before edge holds, adding the push leaves speed magnitude bounded by
  the larger of the two input magnitudes. The cosine toward braking is
  greater than 1/2. A reset before adding the push only helps. Even the
  intended sweep cannot reach a stone two columns away, since
  .799999 + .395 + .300001 < 1.5. Resolving height still finds floor
  under the old footprint. There is no horizontal obstacle.
* On either axis, sneak subtracts multiples of .05 toward zero until
  the move retains support with a tiny inset, or shortens the
  component to zero if needed to stay over the block. Against this single
  square the axis tests suffice. An unaltered position is already safe.
  Any moved coordinate failing our margin must end between .799999 and
  .800001 from center, including rounding. A snap or a suppressed
  displacement leaves that coordinate unchanged.
* In a quadrant, each component of the three pushes varies by at most
  .098001 sin(30.01°) < .0491. Distinct components are separated by at
  least .029399 (1 − cos(14.99°)) > .0009. This uses monotonicity of
  sine and cosine in a quadrant and their flattest endpoint, allowing
  for binary32 rounding. Only one side of the stone can be near enough
  to threaten either particular axis. For a fixed edge and nudge count
  the danger interval has width less than .000003, even allowing the
  position additions. Different counts space these intervals .05 apart.
  Thus at most one heading is unsafe per axis. Two axes can rule out
  two of the three proposals. The [test](test_anchor.py) exhibits
  this case, with the first two moves ending at offset .79999945 on
  X and Z respectively.

Shortening a step leaves its velocity to decay. With drag k =
.546000063419342, after five moves the speed is below .0192, by
bounding the first post-drag speed by .395 k and each later one by
k times the larger of the previous speed and .029401. Push diagonally
towards center. Both components of this slow push have magnitude above
.0294. Each resulting component now points inward with magnitude
above .010 and below .049. Coast four ticks. Total motion on each
axis is below .109 and stays over the stone. Exit speed is at most
(.0192 + .04158) k⁵ < .003. The next move starts from rest.

Aim at a waypoint near the center. Use n slow forward pushes, then five
coasts. Round the distance divided by R/(1−k) to choose n, where
R = .2940000295639038 × .10000000149011612. At most 23 pushes suffice.
With constant heading, summing the geometric progression gives travel
nR/(1−k) less the discarded velocity divided by 1−k. Five coasts
suffice to be below .003 since k⁵ kR/(1−k) < .003. Choosing n costs at
most .0324 in position and the discarded tail less than .0067. Allow
.0004 more for rounding, table direction error below .01 degrees,
and component snaps below 1e−7. All moves before the cutoff have
length at least .003. This leaves both coordinates within .04.
The path follows the segment to that point, with no further edge holds.
In particular the tenth move left at least .010 of inward margin at
the edges and the waypoint is within .253 of center.

## Exact alignment from the settled crouch

The waypoint is usually the center itself. At coordinate +.5 or −.5
the grid spacing changes, so move the waypoint farther from zero. On
a single such axis use magnitude .7527245528447333. With two use
.7242963938673772 on both. Four cardinal pushes or five diagonal-view
pushes respectively, always with forward and sneak, followed by four
coasts, take these exact constants to the center. The last move leaves
less than .003 speed. These 8 or 9 ticks explain the extra time near
zero. A final idle move releases sneak and resets horizontal speed.

## How three moves become an integer

Hold sneak. Write k = .546000063419342 and use the three binary64
pushes a, b, c from the game's heading table at walking strength.
Starting below the speed cutoff, take displacements

    u = a,    v = k u + b,    w = k v + c.

Compute in that order, with the game's rounding. Keep triples with u
and v longer than .01, and w between .001 and .00545. Thus the third
move survives the tiny-motion test and its exit speed is below .003.
The **next triple starts from rest**, however the previous one ended.
Reject individual components close enough to zero to snap against
the floor. All triples stay within .076 of their starting point.

In each axis the spacing s around the waypoint is one of 2⁻⁵³ through
2⁻²⁸. Reject any component such that multiplying by 2⁵⁴ gives an integer.
This excludes every rounding tie on every one of these grids. Adding a
component to a position now amounts to adding a fixed integer number
of spacings. Compute each of the three integers separately and sum.
A reflected triple reverses exactly the corresponding integers. The
code checks both reflection and axis exchange on the full push table.

Choose an initial triple with the right displacement parity on **both**
axes. The first 256 retained coarse triples suffice for all four
possibilities, checked for every pair of spacings. Next pair each triple
with its reflection about X. This doubles its X displacement and cancels
Z exactly. Exchanging the axes does the other coordinate. There is no
need for a wall to hold one coordinate still.

## Checking that there are no missing integers

Use units of twice the spacing. After the parity triple we need less
than .1161 blocks of adjustment per axis. The following covers .13.

* Make coarse triples with the first two headings identical and the
  last almost opposite. For the fine ones choose the first two headings
  near south and aim the third to cancel total X travel. Quantization
  leaves a useful spread of tiny positive and negative translations.
  Random sampling proposes the fine triples. Only coverage of the
  resulting integer sets matters.
* Sort the absolute fine translations with zero included. Let r be half
  the largest gap, rounded down. For each integer from 1 through r, the
  code finds an actual pair of fine translations with that difference.
  Thus two mirrored pairs realize every residual in [−r,r].
* Given one more mirrored pair, the fine translations now cover every
  integer through their maximum plus r. The code checks each gap in the
  absolute coarse translations against twice that radius plus one and
  checks their maximum. Nearest choices therefore suffice for the coarse
  and fine translations followed by one exact difference. Empty triples
  can be padded with idle sneak.
* The position stays on the chosen grid. During a pair the canceled
  coordinate deviates by at most .0761, since the second path retraces
  the signed increments in the opposite direction from the first
  endpoint, with intermediate offsets bounded by the remaining moves.
  In detail the remaining two moves together are shorter than
  .046 + .00545. Coarse motion in the active coordinate has two
  same-sign moves and a third of magnitude below .00545. Over either
  half of the pair it stays between its starting and ending coordinates
  to within .0055. The three remaining pairs each translate by less
  than .000005 and stay within .077 of their own starts. The whole
  calculation stays within .20 per axis of the waypoint. Position
  rounding contributes less than .000001 even summed over all moves.
  This leaves room to the nearest grid boundary and to the stone edge.

This costs 3 + 2 × 4 × 6 = 51 moves before the optional return to ±.5
and the last idle tick. The displacement catalogs are shared across
all positions. Looking up a correction needs a few binary searches
after building the tables for the relevant spacings.

## Actual approaches

Run `python evaluation/bound/test_anchor.py DIRECTORY` after building
`//evaluation/plan`, with NumPy installed. It checks the finite covers,
then generates traces for Minecraft. The test also checked 540 synthetic
approaches in Stride. These included velocities of ±.22 on each axis
moving outward from all four corners at offset .79999, near zero and
as far away as (2500000,4,2700000). Every case reached the same exact
standing start on its stone within 99 ticks including preparation.

On a zigzag with 32 three-block jumps, independently choose one of 16
approaches to each stone. On the opening jump, one lands at X ≈ 1.29976,
still moving east. Use the corresponding correction and pad to 99 ticks
with idle moves. At every stage 16 distinct landings give one identical
departure. The last five-block jump starts with a step backwards, then
five sprint moves. All **2¹²⁸ combinations** finish at tick 3570 by
composition. Sixteen full routes exercise every choice at each stage.
An additional 32 traces test all 65,536 heading indices by alternating
opposite directions and comparing the velocities. Minecraft 26.4.1
matched all 48 traces over 123,392 ticks.

This is a feasibility construction. The extra moves can be expensive.
Using the reset as an optional way to join routes preserves faster
approaches that carry useful momentum. Requiring it at every stone
could lose both faster times and routes that need that momentum.
