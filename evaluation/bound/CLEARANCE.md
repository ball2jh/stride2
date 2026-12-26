# Which freely composable jumps clear real cubes?

Give the [621 displacements](FREEPATHS.md) their vertical arcs and add
a standing player and solid stone cubes. **617 survive** on isolated
pairs of supports. For each there is a finite set of nearby cells whose
absence suffices to make the jump compose. The tests are local even
with cycles, reversals and branches.

There is an infinite family where even this test is unnecessary.
Choose **any sequence of the 271 displacements advancing at least one
block east**, putting a stone at each visited position and nowhere else.
The whole schedule fits, provided the heights stay in the build range.
A change of axis gives the corresponding statement in each direction.

The [solver](clearance.py) retains real horizontal disc pushes, positive
drag and the .76 and .80 gates before and after touchdown. It requires
ordinary jump timing, no clipping except the intended landing and a
valid initial stance at rest at the center. Horizontal motion omits
cutoffs, keys and rounding. The result gives sufficient conditions on
geometry. A mask intersecting a stone is inconclusive. There may be
other ways to steer through it, or faster schedules outside the model.

## Constructing a mask

Take a jump between checkpoints just before touchdown. Include the
preceding touchdown except at spawn. Each endpoint representative and
each axis satisfy

    |position offset| ≤ .76,      |velocity + offset / 5| ≤ .007.

Both bounds hold on their convex hull. This tight relation between
velocity and place matters when steering past a face. The preceding
jump's enclosure covers **any** final air push, so its actual touchdown
may be chosen by the next transition.

For an ordinary displacement choose three vertices of its polygon
containing the displacement in their triangle. At each vertex, propagate
the exact rational control witnesses from all possible representatives.
Enclose the positions on each tick in a rectangle, rounding outward to
billionths. Average the rectangles with the barycentric weights and
round outward again. For every incoming convex combination we can
average the corresponding trajectories with the same weights. They
stay inside those rectangles and end back in the hull. Try another
triangle if the launch or target cube obstructs this one.

Each axis of the player overlaps a unit cube when the centers are
within about .80. Reserve .801, and use 1.801 for standing height.
Run the binary64 vertical jump from every legal integer translation
between −64 and 319. All yield the same intersected rows. The final
vertical move clips to the intended top, since the preceding checkpoint
is within .76 on each axis. At each tick reserve the vertical sweep at
the previous rectangle, then the entire horizontal rectangle spanning
the previous and new positions at the new height. This covers either
order of the two horizontal moves. Merely touching a supporting top
leaves horizontal motion free.

The construction checks that neither endpoint stone belongs to the mask.
Requiring all its other cells empty ensures the predicted motion really
is clear, by induction on the first move that could hit anything. The
test for each edge is independent of the walk used to reach its source.

## Three close calls

* **An adjacent rise.** The target cube already exists during the
  preceding landing. The previous mask's last horizontal sweep includes
  that cube's row and the entire pre-landing rectangle. For the face
  one block east the incoming x offset must therefore be at most .20.
  For a diagonal rise, one of its two faces gives this restriction.
  Work with the 16 corners given by the two bounds above, truncating
  x to [−.76,.20]. For each corner, steer to .46 times the common
  same-sign rise representative. For an axial rise average the two
  lateral reflections. The numerical proposal also projects the second
  move short of the high face while keeping the endpoint fixed. The
  exact swept check decides whether it worked. Reserve both choices
  of face on a diagonal. Every endpoint stays in the original hull.
* **A short drop.** With horizontal offset (1,0) or (1,1) up to
  symmetry, reach the target center at rest on move 13. With offset
  (2,1) and a drop of at least two blocks, use move 14. Verify those
  transitions from all representatives. Wait there in the air if the
  drop lasts longer, then use zero push on touchdown. The next jump
  can use its opening trajectory. The solver distinguishes these
  arrivals by one bit.
* **Directly underneath.** Dropping one or two blocks in place leaves
  the new stance inside the old support. For three, on move 16 the
  feet are only 2.78411 blocks below the old top. The head still
  overlaps the stone when the .76 pre-landing gate requires horizontal
  overlap. Rising in place also obstructs the initial stance. Those
  four cases fail even on isolated pairs. For drops of four through
  seven blocks, choose the side of the old stone by the sign of the
  incoming x offset. In the positive half use the 16 corners as above,
  with x in [0,.76]. Leave the stone before the descent crosses it
  on move 12, stay clear through move 16 and curl back under it.
  Aim for (.6715495,0) at velocity (−.1291675,0), the average of the
  two level representatives after swapping axes, reversing x and
  averaging lateral reflections. Reflect the whole solution on the
  other half. Reserve both sets of cells, without averaging the two
  escape directions through the obstacle.

## Why all forward words fit

Every mask for a forward jump of length x along the axis lies between
columns −1 and x+1. Only the immediately preceding and following
stones can possibly interfere. For all 73,441 ordered pairs check
that the second destination clears both masks of the first jump,
and the first source clears the second jump's mask, using the opening
version after a return to rest. This proves the result at all lengths.

For example, use (0,0,0), (1,−2,0), (4,−2,2). The mask from arbitrary
momentum would include the old stone. The first jump restores rest,
so the second uses its opening mask. Both graph bounds give 27 ticks.

## Checks and replay

Run `PYTHONPATH=evaluation/bound python -m unittest test_clearance`
with NumPy. The [tests](test_clearance.py) check both versions of each
mask, the forward-word argument and the same sixteen mixed branching
courses as before. All sixteen retain the same 568-tick optimum. The
outer bound ignores obstacles and includes every unclipped walk.

With SciPy and `//evaluation/plan` built, pass a fresh output directory
to `python evaluation/bound/test_clearance.py`. Minecraft 26.4.1 matched
all 617 individual jumps from spawn over 10,814 ticks, including a hold
and all four drops directly underneath. It also matched the 27-tick
example. These are independently fitted game inputs. They verify the
individual examples, without establishing arbitrary composition or
optimality in the game.
