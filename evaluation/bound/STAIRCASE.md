# 11,801 optimal endings in fifteen comparisons

Put the start at (0,0,0) and the goal at (1,0,1). On tick 896 from
spawn, over 2⁹⁸ different positions on the start cube are possible with
everything else identical and the player at rest. Among them are 11,801
players who can each win in one tick. **No two can use the same input.**
Even if the input is free to vary, a union of convex regions representing
the one-tick winning set on these reachable states needs at least 11,801
pieces.

Yet [solve](test_staircase.py) finds an optimal ending anywhere on this
square with at most fourteen comparisons on Z and one on X. The useful
structure is the ordering of controls. Materializing all the regions on
which the optimal choice changes would hide that structure.

This is a hand argument with executable checks for the
[stone tick](../../engine/src/movement.rt). The optimum starts at the
given state. Nobody needs 896 ticks to solve the original course. The
piece count is for this game's finite precision. It gives no exponential
lower bound in course length or on the work of answering one query.

## The exact query

Start standing still as at spawn with X and Z each in [.526, .673].
A win needs both displacements above .026. A jump cannot finish grounded.
The floor prevents falling, there are no horizontal obstacles, and the
player stays over the start on every ordinary move. Sneak cannot hold
the player back here. It starts slowing pushes on the next tick.

Index the view in 65,536ths of a turn. For `war` at index k the push is

    X(k) = C cos(k) − C sin(k)
    Z(k) = C cos(k) + C sin(k)

using the game's table and C = RUN × DIAGONAL. Multiply before adding.
Forward with right strafe gives the same choices after a quarter turn.
The test checks the table symmetries and all these facts.

* Outside −6100 through 6100, at least one component is below .026.
  Every index inside is selected by the corresponding binary32 yaw.
* In that interval X decreases strictly and Z increases strictly.
  Find the first Z that reaches the goal, using the game's rounded
  overlap comparison. If X falls short, every later X also falls short.
* Every adjacent pair satisfies X(k+1)² + Z(k)² > .129². If the search
  fails between the two headings, the required displacement exceeds
  .129 in length, up to rounding below 10⁻¹⁴. At either outer end the
  same conclusion follows from .127² + .026² > .129². A single key
  even at a sprint delivers less than .128, and walking is slower.
  So no other key choice can save the tick.

When this fails, `war0,war` advances more than .23 on each axis after
ground drag. Even the low corner needs less than .175. Thus the query
gives the fastest route throughout the square.

### Can an unusual yaw create a new direction?

Write t = |binary32 radians| × SCALE, rounded to binary64. The engine
takes the integer parts of t + .5 and (t + 16384) + .5, then masks to
16 bits. The second index is exactly a quarter turn ahead until signed
64-bit saturation. Above saturation both indices are 65535, too small
in sine magnitude to win. Here is how `test_quarter_turn` checks the
rounding without scanning billions of yaws.

* Within one binary64 spacing interval between consecutive powers of
  two, adding 16384 translates by an even number of spacings all the
  way up to 2⁶³. This commutes with rounding, including ties.
* For t below 2⁴⁰, trouble therefore requires crossing a power of two
  2ᵉ while adding 16384 and .5. Include all t below 16384 as well.
  A different integer part requires t near a half integer m + .5.
  Check m from max(0, 2ᵉ − 16385) through 2ᵉ for e = 14 through 39.
  Only the nearest binary32 radians to (m + .5) / SCALE need testing.
  Each addition errs by at most 2⁻⁵² times its result, so even allowing
  the product and division, the relative tolerance is below
  10⁻¹⁰ (worst at .5). Half the binary32 spacing exceeds 10⁻⁸ in
  relative terms.
* At 2⁴⁰ and above, half a binary32 spacing scaled to index units
  exceeds 16385. Even the nearest binary32 radians to each boundary
  through 2⁶³ miss it by more than that, ruling out a crossing.

## A losing point between any two winners

For k from −5900 through 5900, subtract the push from the goal's near
corner, allowing for the half width and overlap tolerance. Round each
starting coordinate upward to a multiple of 2⁻³⁶ with a tiny margin.
Check each winner. The resulting points have strictly increasing X and
strictly decreasing Z.

From any earlier point take 1/65536 of the way to any later point.
Both coordinates are exact multiples of 2⁻⁵². Even granting the X gain
toward the last point and charging only the Z loss toward the next
point, the query needs two ticks. Every actual point on these chords
at this fraction therefore loses the one-tick race. This rules out one
convex piece containing two winners. A common winning input would also
win between them by monotonicity on each axis.

## Writing both coordinates without a wall

Crouch, walk diagonally twice, then push back once. Repeat the three
moves. Both coordinates are now about .599376. A three-move walk of this
kind leaves less than .003 horizontal speed after drag. The next tick
begins from rest. Reflect the three directions to undo the long excursion
on one axis and double the small displacement on the other.

To find the fine adjustments, vary the first two directions slightly
around a cardinal. Aim the third nearly opposite so the displacement
along the other axis is as close to zero as possible. Sort these walks
by that displacement. Subtracting nearby walks after reflection gives
exact steps of size 5ⁱ × 2⁻⁵² for i = 0 through 14. Seven larger steps
extend the range.

The [test](test_staircase.py) checks both signs on both axes, starting
from adjacent binary64 positions. On [.5, 1) adding a fixed move
translates by a fixed number of spacings except at a rounding tie.
A tie cannot preserve adjacency. Check it after every move, with the
same velocities and flags. All walks end below the reset threshold.
Their excursions on the axis being written stay within .01 of the
interval between the endpoints. On the other axis they stay between
−.006 and +.076 relative to the starting position.

If every integer from −r through r is writable, adding −2 through 2
copies of a step d ≤ 2r + 1 covers through r + 2d without gaps.
All partial sums stay in the final range, inside [.526, .673] on each
axis. Thus the excursions stay in [.5, 1), the start is always underfoot
and the active axis always falls short of the goal. Pad unused moves
by holding crouch. Release to rest. This reaches the full Cartesian
grid at tick 896, including every separating point above.

Minecraft 26.4.1 matched 22 complete traces from spawn (19,739 ticks),
including every adjustment, seven one-tick endings, nearby misses and
two-tick recoveries. Separately, from the specified rest positions,
Minecraft confirmed all 11,801 last moves and 11,800 misses 1/65536 of
the way toward the next point using the earlier input. All 65,536
entries of the sine table agreed. The argument about all other controls
comes from the checks above.
