# Findings

What we have learned about Minecraft movement and about planning it. Each
entry says how far the evidence goes. Add one when it would change what
someone tries next, and remove it when code or a proof says it better.

"Tested" means a test or challenge replays it and Minecraft Java 26.4.1
agrees. "Measured" means it held on the courses named. Older prototypes are
on the local branch `archive/scratch`, and the landing optimizer is at the
tag `landing-study`. Paths below starting `scratch:` refer to that branch.

## Movement

Most of these are pinned in [findings.rt](engine/src/tests/findings.rt).

- **A sprint jump pushes the way the player looks**, not the way the keys point. In
  water a sprint outlasts the forward key, so the two can differ.
- **Height moves first, from where you were.** A landing needs the block under
  you one tick before you land. A running tick stays grounded if either end is
  over floor, so a jump may start up to a tick of running past the edge, and a
  sprint can cross a one-block gap. This predicted all 4,293 landings and all
  but one of 29,726 running ticks in recorded and random routes.
- **You can stand on nothing for a tick.** That one exception starts and ends
  over void. X resolves first, clips past a stone, then steps up by zero.
- **Catch a vine on entry or brake on the next tick.** In
  [last grab](evaluation/challenges/jumps/climb/last-grab.course), the
  footprint touches the vine on tick 12. The center of the feet enters
  on tick 13, just 0.0244 blocks above the bottom. Jump on 13 and the
  climb starts after the move. Wait until 14 and even the 0.15 fall limit
  carries the player below the vine before jump takes effect. Holding
  sneak with jump on 14 stops the fall before the move and starts the
  climb after it. The two finishes take 25 and 26 ticks. Minecraft
  matched both and the fall.
- **A jump into the edge of a ceiling keeps its push but gains no height.** The
  blocked sideways move is retried at floor height, so the player lands two
  ticks later. The fastest low tunnels open with it.
- **At a corner, the longer sideways move goes first.** Cutting a corner in one
  tick is only possible in one of the two orders. Leaving this out made a neo
  and its mirror image differ by two ticks.
- **One rounding bit at a wall decides the next jump.** Minecraft compares
  the input angle with the clipped motion. The cosine can round just above 1,
  outside the domain of arccos, and the hit then cancels sprint. Position and
  velocity stay identical.
- **Moving or turning the world changes outcomes.** Coordinates round
  differently one block away, and axis order depends on speed with X winning
  ties. Reuse a route elsewhere as a suggestion, then replay it.
- **Slow motion resets.** Horizontal speed below 0.003 becomes exactly zero
  on both axes at once. Discarding a little sideways speed can raise the
  speed carried out of a jump.
- **Turn aside to keep going forward.** In [this jump](engine/src/tests/findings.rt)
  tick 8 leaves z speed −0.02366. Pushing straight south with `war45` adds
  0.026, leaving 0.0021294 after drag. It vanishes next tick. Turning 5.36°
  still loses the speed, but 5.37° adds enough sideways speed to keep both
  components. Resume straight south for five ticks and finish at z = 0.70214
  instead of 0.69380, just over the 0.7 needed. At 15° too much of the
  push goes sideways and the player misses again. Minecraft matched all four.
- **Pushing back can prevent a later fall.** In
  [tunnel-60](evaluation/challenges/jumps/technique/tunnel-60.course) a single
  backward tick on 59 keeps the bump rhythm. Without it the player misses the
  floor on tick 75.

- **The game changed between versions, only in turning.** 26.4.1 rounds the view
  angle to the nearest sine table entry, treats negative angles as mirror
  images and makes the four compass directions exact. 26.2 cut the angle off.
  Routes from one version drift by about 0.00001 blocks a tick in the other.
  With that one formula swapped, the older Stride and Shakey simulators, each
  written separately for 26.2, matched this engine on all 124,900 ticks of
  437 recorded routes and 1,353 random ones.
- **Standing still is not motionless.** A resting player carries the downward
  speed of one tick of gravity, and the floor holds it back. We used to start
  from zero, which made the first walking tick leave the ground: a state no
  player can be in. From the real start, 83 of 83 recorded jumps and
  routes that open with a jump still worked, but only 47 of 160 that open by
  walking.
- **Rare neighbors hide wrong rules.** Falling water pulls down beside a solid
  side, and leaves have none. We misread that and gave them two. Some 900,000
  random ticks and 600 routes missed it. The first whole map that led through a
  waterfall among trees did not.
- **Block shapes are few and orderly.** Of 1,311 blocks, 460 are always full
  cubes, 251 are never solid and 600 have another shape. Those come to 341
  distinct shapes of at most 15 boxes, with every edge on a multiple of 1/32 of
  a block. Counting grip, bounce, water and other effects too, there are 559
  kinds. Minecraft agreed on 927,960 ticks of random players among them, and the
  test noticed 23 of 25 rules broken on purpose. It missed a tie between two
  supporting blocks and the last bit of air under a roofed water surface. Left
  out are blocks that move, that shift with their position, like bamboo, or that
  only a server can change.
- **Empty space can hold a step.** A shape is a grid of cells, and stepping up
  tries the height of every grid line within 0.6, even one with nothing solid
  at it. Trying only the heights of solid boxes went wrong in random play.
- **Sneaking keeps speed at an edge.** The game shortens the move but not the
  speed, so a player can wait a tick at the edge and jump with the run-up it
  had.
- **Ducking opens faster jumps.** A crouched player is 1.5 blocks tall instead of
  1.8, from the tick after the key goes down. Sneaking on two ticks around
  takeoff gets past the block above
  [lip-bump](evaluation/challenges/jumps/technique/lip-bump.course) and takes it
  from 15 ticks to 9. Nobody can do it in 8. Long searches that offered no
  ducking had stuck at 16. A bound that leaves out a control is a bound on
  something else.
- **A wall forgives a tiny overshoot.** Being stopped by less than 0.00001 of a
  block costs no speed, so a player can arrive at a wall and keep going at it.
- **Thin floors feel like what is under them.** The game looks half a block down
  for grip and a fifth for bounce. A slab on ice is slippery, and a carpet on
  slime bounces.
- **Sneaking is faster at an angle.** Two keys together move a sneaking player
  as fast as each would alone, along both axes, so 41% faster than one key.
- **A bounce gives back about 70% of a fall** from five blocks onto slime, and a
  bed about 40%. Air drag takes the rest.
- **Soul sand and honey slow a player just above them.** The game looks half a
  block below the feet, even in a jump.
- **The game takes a tick to forget water.** A player who has just left it is
  still pushed by a current of zero. All that changes is the sign of a zero.
- **The live game follows the model exactly.** All 438 recorded routes, 43,871
  ticks, played in a real client on a real server without fall damage, had the
  same position, speed and ground bits on every tick.
- **A painful fall knocks a route off course.** The server answers by sending
  back its own idea of the player's speed a tick or two late, mostly losing the
  sideways part. 40 recorded routes fall four blocks or more somewhere. With
  damage on, only 17 of them still reached the goal.
- **Other blocks need a still world.** A live server lets water spread and drops
  what is not held up, so the live test freezes everything but the player. Then
  235 of 239 routes matched on every tick. Two others matched when played again.
  Freezing in powder snow, which only the server knows, slows one more, and one
  course never came up as written.
- **The server echoes sprint.** It repeats the player's own sprint flag back a
  little late, and a stale one can switch sprint on or off for a moment. A
  held sprint key hides it. Seen on about one live run in fifty.

### Waiting one more tick can lose a jump, then win it back

On [Arcade 3](evaluation/challenges/chains/arcade-3/2.course), an approach
to the glass pane at (15,2,2) took 83 ticks. With the same 64 inputs
afterwards, stopping there with sneak for two or three ticks worked.
Zero, one, four, five and six all missed. What can a planner safely
forget about the wait?

The [small replay](engine/src/tests/findings.rt) needs just a start, a
pane at (1,0,0) and a goal at (4,0,0). Run `war-64.55,war,war,war`,
hold only sneak, run east twice with `war-45,war`, then jump east with
`wrj-90` and eleven `wr`. Waiting 1, 3, 5 or 7 ticks wins. Waiting
2, 4 or 6 loses the floor on the second running tick. Seven brings
the speed below 0.003 and the next tick zeros both components.

The pane starts at z = 7/16. The player's center must stay above
about 0.1375 for the second run to start over it. Let m be the
remaining room and u the speed toward the edge. Here u is below
0.05, so another sneak either takes the entire sideways move or
holds it all back. Running east instead takes the entire move.
Thus we can read six different release times off **one** sneaking
trace. Write 1 for a move that fits and 0 for a hold. In real arithmetic

    b = 1 if m > u, otherwise 0
    m' = m − b u
    u' = k u,  k ≈ 0.546.

Before the speed cutoff, **0111 cannot occur**. After the zero there
is at most u of room, and the next three moves want
(k + k² + k³) u ≈ 1.00689 u. This excludes 12 of 64 six-bit words.
Every other word actually occurs. Vary just the first yaw from −63.50
to −66.80 in steps of 0.01 degrees. The test checks both the sideways
move and the outcome of the entire jump. Minecraft 26.4.1 matched all
2,648 replays for waits of one through eight ticks (59,580 ticks).

**One search bucket contains 47 different words.** After one tick
of sneak, all 305 angles from −63.76 to −66.80 share the
[bucket](engine/src/search.rt) (11,16,1,1,−2,−1,1) at `a3de44b`.
Take just −65.09, −65.82, −66.24, −66.48, −66.61 and −66.69.
Among the six release times each of these arrivals wins at exactly
one, in order. Keeping any five loses a continuation. This tests
those particular inputs. A search free to change direction, wait
longer or jump earlier can still find other routes.

### When landing farther forward costs a tick

Put a stone at (0,0,3) and the goal at (5,0,3). Take `wrj-34.6,wr10`
and ten more `wr`. Change only −34.6 to −39. Both land on tick 12.
Even **with free choice of all subsequent inputs**, the second player
needs an extra tick. Both have to retreat on the same block to finish
as fast as possible.

| First yaw | Landing X | East speed | First steps back | Fastest remaining time |
| --- | ---: | ---: | --- | ---: |
| −34.6° | 1.19434 | .00710 | `war135` | 16 |
| −39° | 1.29330 | .01099 | `war135,war68` | 17 |

Then run three ticks with `war-45`, jump with `wrj-90` and take eleven
`war-45`. Minecraft 26.4.1 matched all four combinations of opening
and ending (114 ticks). Swap the endings and both fail. The first
player comes up short and the second loses the floor before takeoff.
These times start at the two landings. With the exact tick 12 states
passed to `--from`, the planner at 329081b found 17 ticks for both at
100,000 steps. At the default four million it found both optima,
reaching 16 ticks after 1,569,679 steps on the first.
The [integer check and replays](evaluation/bound/test_retreat.py) use
the following argument about the [stone tick](engine/src/movement.rt).
It is a hand argument with rounding allowances, outside the AnTT proofs.

**The strip that cannot launch far enough.** Suppose X never falls
below 1.17. At every ground contact before reaching the goal, X is
at most 1.505 and east velocity at most .112. At X ≤ 1.301 with
sneak up, improve the velocity cap to .073. Both arrivals qualify.

* A ground step needs a supporting footprint somewhere in its sweep,
  even on a step retry. It can finish beyond 1.301. Another step
  starting out there must come back to regain support. The other
  stone at X = 0 has the same edge. Falling below the tops loses.
* An ordinary step ending inside the strip advances at most .131.
  Ground drag .546001 leaves less than .073 even allowing .00032
  for discarded motion. Sneaking can shorten the move without losing
  speed, but slows the **next** ground push to at most .0553, even
  sprinting diagonally. Hence a step from inside wants at most
  max(.073 + .1301, .112 + .0553) east. This preserves both outer
  caps, including the step past the edge.
* Even jumping back onto a stone cannot break the caps. A level
  jump lands on move 12. Move 11 ends at X ≤ 1.301 for a return.
  Across moves 10 and 11 together there is at most .131 of advance.
  Neither move can be held back by sneak. Move 10 starts too high
  and by 11 the fall already exceeds step height. If the second move
  exceeds the air push .0261, the first is positive and at least
  the second minus .0261, even allowing resets. This leaves at most
  .073 speed after air drag. Apply the same argument to 11 and 12
  if the landing ends inside. Otherwise the overhang is at most
  .073 + .0261 plus rounding and the speed at most .091.

From the outer caps, even granting .3301 on launch and .0261 in air,
X after 11 moves is at most 4.694455. Landing needs 4.699 before the
horizontal part of move 12. That cap applies to every flight from
the strip, even one that turns back in the air. Some retreat below
1.17 is necessary before the final jump.

**When must it start?** Two jumps already take 24 ticks. For any
faster finish the first crossing below 1.17 is therefore a ground
step with nonpositive east velocity. Even two further runs leave
both outer caps intact, so at least three more runs are needed.
The second arrival cannot cross on its first step since
1.29329 + .01098 − .1301 > 1.17. The two replays attain both bounds.

**Two replays per region.** Each ending is optimal throughout a box
of starting states. Keep the other fields as on tick 12. In both boxes
take Z in [2.71, 3.35] and south speed in [.10, .23]. The endpoints
here are binary64 numbers.

| X | East speed | Ending |
| --- | --- | --- |
| [1.171, 1.195] | [.006, .0074] | One step back, 16 ticks |
| [1.291, 1.299] | [.010, .012] | Two steps back, 17 ticks |

The same lower bounds hold throughout. Even at the low corner of
the second box, 1.291 + .010 − .1301 > 1.17. For feasibility, replay
once with all four coordinates low and once with all high. With the
same pushes and drag, rounded addition and multiplication by a positive
constant preserve order. Check inductively that the same rules apply
between the two traces.

* The initial speed prevents a reset. After each push the two extremes
  have the same sign on each axis and stay clear of snapping and
  discarded motion. After drag the magnitude of east velocity exceeds
  .03, so the next move also avoids reset.
* Z stays over the row. Both extremes cover the stone at the start
  of every run, including the last run past the edge. There is no
  sneak or wall. Only the vertical move clips. Both cover the goal
  just before the downward clip on move 12 of the jump and still
  cover it afterward.

This argument uses the particular contacts. Two winning corners alone
would say little if an interior player could hit a wall or lose the
floor. To check that the boxes include real arrivals, use first yaw
−360k/65536 degrees and keep the rest of the opening. Indices 6117–6304
reach the first box and 7081–7147 the second. Minecraft matched all
255 complete routes (7,207 ticks).

### Forty-six bits, one bit, then none

How many arrivals can share one representative if **every fixed
continuation** must keep its outcome? In [one six-cube world](evaluation/bound/test_wall_memory.py)
2⁴⁶ players stand still on the same stone at tick 193. They agree in
every bit except Z, which spans less than 1/32 block. Each has a
405-tick ending that wins for it alone. Yet fourteen common inputs
reduce the whole family to exactly two classes. One idle tick then
makes them identical.

**For fastest arrival on that same course, one class already suffices.**
The same seven inputs win optimally from all 2⁴⁶ players. Walk west
twice with `w90,w`, then take five `war135`. Z stays fixed. All footprints
cover the same rows of cubes throughout. The player runs one move
past the edge and the [step retry](engine/src/collide.rt) crosses
the gap. Six maximum runs from rest advance at most 1.383900
blocks, short of the 1.399 needed. A jump cannot come down in six
ticks. The walls at foot height block the same horizontal moves
at launch height and on the ground, so no step retry shortens a jump.

For a fixed goal in a static world, if one ending replays throughout
a region and a lower bound for that whole region matches its time,
keep one ending and the earliest prefix. This works even when no two
players have the same set of winning continuations. A shared fastest
way to an intermediate stone gives no such guarantee for the next jump.

**A rule for any dry stone contact.** To preserve every future input
on full stone cubes, compare players after three normalizations. Keep
all unmentioned fields equal. Use the exact [tick](engine/src/movement.rt)
comparisons.

* Replace both horizontal speeds by positive zero when their squared
  length passes the reset test. No current acts before that test.
* Compare the jump waits after subtracting one, stopping at zero.
* Compare the sprint decision for forward alone and for forward with
  sprint. All other keys give the same decision or force sprint off.
  A hard hit forces both answers off. With the previous sneak still
  slowing the player, even the sprint key cannot start a new sprint.

Every field so discarded has had its last use by the time the push
is computed. Equal normalized players therefore have identical
successors for each input. In particular, stopping alone gives no
reason to discard a position bit.

**Writing Z.** Jump to (0,0,2) and walk against the east wall.
Sneak almost into it twice. The wall kills X speed. The second move
leaves less than .003 horizontal speed, so the next move starts from
rest. The two Z moves survive. Subtract a similar pair by reversing
its Z pushes. One such difference is exactly one binary64 spacing,
2⁻⁵¹ blocks, throughout 2 ≤ Z < 4 wherever the walk is clear.

The test replays each four-move word and its reverse in Z from two
adjacent coordinates. Addition of a constant on this grid translates
by a fixed integer unless rounding breaks a tie. A tie would send
both answers to even indices, so checking adjacency after every move
suffices. The wall, pose and grip are fixed, sprint is off, the moves
exceed the tiny-motion threshold and each word ends below the reset
speed. The first word itself supplies the adjacent starting point.

If every integer in [−r,r] is available, adding −2 through 2 copies
of a word of size d ≤ 2r + 1 covers through r + 2d with no gaps.
The 21 words cover more than .027 blocks each way. Pad unused moves
with sneak and release to rest. Write B + i spacings, where B is the
opening position and −2⁴⁵ ≤ i < 2⁴⁵. Idle ticks preserve the difference
indefinitely.

**Reading Z.** For a proposed index j, add a correction and eleven
identical two-move walks so Z is E + i − j in spacings. E ≈ 3.258422
blocks is the last position from which `wac45` fits above the stone.
The corrections run near 2.83 or 2.70, with less than .028 total
word displacement and .042 excursion within a word. The approach
walks advance .038818 each, backing up .002761 on the second move.
Even with the full 1/32 error, all eleven fit.

Try a twelfth. If i > j, sneak holds back the entire .041578 move
because it is below .05. Velocity survives, so the second move and
all subsequent translations still work. Retreat fifteen walks and
correct again so equality puts Z at the first coordinate overlapping
the goal at (−2,0,3). Jump straight west. If i < j the player falls
short in Z. If i > j the lost move exceeds the whole spread, so the
player again falls short. Checking both adjacent sides of the edge
and goal suffices because both footprint comparisons are monotone.

**Erasing Z.** Instead walk west twice, coast eight ticks and walk
north four times. X is now fixed at .27311. Before the last move
Z ranges from 2.381 to 2.413. Everyone hits the north wall at
(−1,1,1) by more than the speed tolerance, fixing Z at 2 + half
the player's width. Subtraction and addition here give that exact
dyadic coordinate. Only the hard hit flag can differ. At the two
extremes `wrj45` followed by eleven `wr` wins only for the hard hit,
which cancels the sprint jump and avoids overshooting. An idle move
clears the flag for both. This merge applies after those common
inputs, with their time charged.

Minecraft 26.4.1 matched both translation checks, both seven-tick
finishes, the four impact traces and 100 index pairs (61,448 ticks).
The pairs use all crossings of the endpoints and −1, 0, 1, then 25
random interior j with i at j and its neighbors (Python Random(16635)).
Only the argument above covers the full family.

## Geometry of a jump

- **Landings form a ring.** With no walls or resets, a 12-tick sprint jump
  displaces the player by 4.70 times the incoming velocity, plus a launch
  push of 1.54 blocks in one free direction, plus 1.11 blocks of air steering
  in another. The law of cosines gives both angles for any point on the ring.
  [aim.rt](engine/src/search/aim.rt) uses this instead of trying angles.
- **One jump from rest reaches a stone at the same height when
  x² + z² ≤ 13**, or 10 with eight directions. One block higher the limit is
  8 either way. Measured by search over every offset within six blocks. The
  exclusions are not proved.
- **Speed out of a jump is a small convex problem.** With free angles, no
  walls and no resets, the best exit speed for a landing needs at most four
  landing prices instead of twelve angles. It matched the best steering found
  in 158 of 204 random cases. The rest wanted one weaker push, usually a
  softer takeoff, and lost at most 0.03 blocks per tick
  (`scratch:speed/relax.py`).
- **Eight directions leave holes.** Two workable arrivals can have a midpoint
  that fails. Rounding a smooth trajectory to eight directions missed a
  landing it had cleared by 0.17 blocks (`scratch:round6`).

## What the challenges measure

- **A set picked by the planner cannot fail it.** Map sections were cut between
  random platforms in a clear straight line, which left out every neo, and
  sections nobody solved were mostly dropped. At four million steps 133 of 149
  were solved. Of those sections, 38 routes fell more than six blocks at once, past
  the jumps, and 17 had fewer than four jumps. All but one of those are gone.
- **What cannot be avoided was meant to be jumped.** Scenery offers many ways on
  and a course few. In a generous graph of jumps, platforms that every way must
  cross trace the course without knowing where it begins. Difficulty alone found
  roofs instead. [chains.py](evaluation/challenges/make/chains.py) cuts sections
  this way.
- **The planner lacked stepping stones, not jumps.** With forty million steps it
  solved 66 of 106 such sections. Told which platforms come next, it solved 104.
  It now [finds them itself](#from-landing-to-landing).
- **Whole maps are another matter.** LinkCraft's bonus maps number their
  checkpoints, so their makers give both the way and the difficulty. The
  planner that solves 101 of the 104 sections above solves 10 of these 139
  legs at four million steps and 19 at forty. The sections were cut where a
  graph of jumps saw a way, which leaves out slime, most ladders and rooms on
  several floors. These maps are full of them. LC Bonus 8, 9 and 10 have none
  solved yet.
- **Distance makes it worse.** Of 16 stretches with 18 or more jumps, each with a
  known route, the planner solved 3 at four million steps and the same 3 at forty.
- **One perfect hint is too little.** At `a3de44b`, the planner solved 32
  of 75 open chains and long courses at four million steps. Give it a block
  under the recorded player near the middle tick. Spend two million on
  reaching that block, then two million from the fastest actual arrival.
  This gained four courses and lost five. On 30 of the 43 original misses
  it never reached the hint. Even starting the second half from the exact
  recorded player, it solved only 25 of those 43 second halves. A single
  split still leaves long searches on either side.

### How much work buys a given route time?

At `49dd90c` the [six cubes of Side Step](evaluation/challenges/jumps/chain/side-step.course)
took 1,302,880 steps to get within 5% of the recorded time. The
[258-block journey](evaluation/challenges/terrain/journey/1.course) took
10,419. Both searches had a two-million-step limit. Side Step went from
38 ticks at step 287 to 36 at step 634, then 31. On the journey the
first 883-tick route qualified against 858. Require the record and the
order reverses. The journey takes 1,666,573 steps.

**Two costs.** Take the first `at` that meets the target in that run of
`Course::plan`. Count any overrun and rank misses together after all hits.
Of 486 open courses with records, 479 got a route, 350 came within 5%
and 265 matched or beat the record. On 130 held out the counts were
126, 87 and 48. Search steps exclude some work, including building the
terrain heuristic. A recorded route can still be beaten.

- On the 156 open courses with records of at most 40 ticks, horizontal
  start-to-goal distance had Spearman correlation −.08 with work to get
  within 5%. The extra horizontal distance traveled beyond the straight
  line between the actual replay endpoints had .64. The fraction of
  one-degree changes that spoiled the replay correlated .50 with work.
- Above 100 ticks (134 open, 49 held out), the number of blocks placed
  including fills correlated .73 and .83 with work to find **any** route.
  Horizontal distance gave −.26 and −.15. At 5% the block counts gave
  only .32 and .51. The long journeys tend to be open. A goal near the
  start in plan view can be a long climb through a crowded map.
- Fit the rank of work at 5% on the open set by least squares. The order
  given by `ln(1 + blocks) + 5.77 × missed fraction` correlated .640 on
  open and .635 on held out, against .51 and .21 for record length alone.
  Among pairs within a factor of 1.25 in ticks and two in blocks, with
  missed fractions at least .5 apart, the more sensitive route took more
  work in 1,548 pairs, less in 412, with 98 ties. Held out gave 83, 9 and
  3. Pairs reuse courses.

Change yaw by ±1° for one tick at the start or on a press of jump,
sampling at most twelve such ticks evenly by index. Replay all later
inputs unchanged. Count a miss if the goal is never reached. This
measures the recorded route, including any later propagation of error.
It needs a witness and says nothing about how much room another route
has. The correlations are exploratory and depend on the course mix.

**Where the slope changes.** At four million, ask for 24(n + 1) ticks on
[the row of n forks](#can-every-choice-of-fork-be-optimal). Removing the
unused side of each pair leaves the same witness. On nine lengths from
8 to 169 forks the first successful fit then cost exactly 122n + 123
steps, one per stand plus five per route tick. With both sides present
the fit tries to visit *both* stones per fork. At 102 forks it spends
18,789 on that route and 11,912 more to reach the target. At 103 forks the
[12,000-step jump pass](engine/src/search.rt) runs out. The total
jumps from 30,701 to 83,168. At 114 forks even the initial 36n + 24
schedule no longer fits the 4,096-tick horizon.

On the forced 128-fork row add 256 unreachable stones at height 16.
Move just one from (270,16,20) to (270,16,19). [Landing search](engine/src/search/legs.rt)
charges a step per stand in the neighboring ten-block tiles **before**
checking distance. That stone moves into a tile scanned at seven
landings. Before the move the row scan cost 515 and the jump pass
used exactly 12,000. After it the 3,096-tick route took 48,817 steps
to find instead of 12,515. Each answer replayed bit for bit in both
worlds. The discontinuity comes from the planner's allowance.

**One more step can lose the route.** Sweep independent limits of
2k, 8k, 32k, 128k, 512k, 2M, 4M and 6M. At 4M the open set had 384
within 5%. At 6M it gained 28 and lost 20. Held out went from 94 to
107, gaining 15 and losing two. Across both sets 71 routes got slower
and three disappeared between those two limits. Over the whole grid,
522 courses hit the target at least once, against 499 at 6M alone.
Ranking the first successful **limit** on the grid, with misses last,
gave .66 on both sets for the same two-variable fit. The grid can miss
cheaper successes. Trying all limits costs extra.

At 6M [the planner](engine/src/search.rt) changes from `brief` to
`attempt`, with a smaller initial guess and different follow-up searches.
On [the ladder](evaluation/challenges/jumps/climb/ladder.course) 5,999,999
steps found 64 ticks, 6,000,000 and 6,000,001 found no route, and 8M
found 64 again. On [natural terrain](evaluation/challenges/terrain/natural-64/11.course)
the same one-step increase took 285 ticks to 316. A binary search
for the first limit that works can skip a success.

Build `//evaluation/plan`, then run the [experiment](evaluation/bound/scaling.py)
with `python evaluation/bound/scaling.py --heldout` for both sets or
`python evaluation/bound/scaling.py --forks` for the controlled cases.

## Sets of players

Once you fix when to jump and which side of each wall to pass, every tick is
linear in pushes that lie in discs. All the players who follow that choice
form one convex set of places and speeds. The planner searches over these
sets. The prototypes are on the local branch `study/sets`.

- **Height is a small timetable.** Steering never changes it. The courses
  tried needed tens of combinations of height, fall speed and contact. A flat
  jump lasts 12 ticks, 11 under a three-block ceiling and 3 under a two-block
  one.
- **Sampling can discard a turn.** On open floor, sampling 625 directions
  kept 20 of 37,090 timings at 72 ticks. [An exact comparison](#when-one-axis-can-compare-turns)
  leaves 6,062 without a single replacement. The 20 can cover every
  endpoint with 3.003% extra push.
- **Prices make it fast.** The furthest reach of a set has a dual with one
  price per limit. Carrying prices back and a covariance forward through the
  ticks solves it in about ten microseconds, against thirty milliseconds for a
  general solver. Starting from an earlier answer is slower than starting
  afresh.
- **Stop only where something could happen.** Fly through open air in one go,
  and compare sets after a wall, floor or ceiling cuts them. Choosing whole
  flights first drowned in wall sides. Comparing on every tick wasted most of
  its work in open air.
- **Missing every block means being in one empty rectangle.** Splitting on the
  sides of each block instead took 20 GB on rough terrain.
- **The goal can sit in the middle of a set.** Judging a set by its extreme
  members alone threw away sets that held the goal. Points between two members
  are members too.
- **Coarse first.** A tolerance of 0.3 blocks finds most improvements at once.
  At equal time, sets cut the excess over the best known routes from 3.9% to
  3.2% at half a second and from 2.5% to 1.1% at about ten. On held-out courses
  they were 2.4% shorter at ten seconds than the guess alone.
- **Finishing is not a proof.** An early version ran out of sets on 69 courses
  and seemed to show nothing was faster. A missing movement rule hid shorter
  routes on several, one by five ticks. Sets are also compared in sampled
  directions and leave out rounding.
- **Checkpoint grounded sets by their extreme members.** Summarizing a landed
  set after 14 ticks as the convex hull of its measured 4D vertices (smoothed in
  [reach.rt](engine/src/reach.rt) with log-sum-exp and its softmax covariance)
  keeps solver passes short on long routes, and full history is flattened back
  for exact extraction. At 10M steps this cut excess on the 449 open courses from
  2.1% to 1.7% (427 solved, 2× faster wall time) and on the 101 held-out courses
  from 2.3% to 0.4%.
- **Wall hits were hard to judge.** Sets leave out ticks that end held back
  by a wall, and speed resets. 65 of 437 best routes have one. On the six of
  those we could search to the end, sets did as well or better without. Most of
  the others are real maps and towers that ran out of time, so this is weak
  evidence. The [chest turn](#when-a-wall-saves-a-tick) now gives a reason
  to search for wall hits.

The parts have prior work: convex single jumps in ParkourCalculatorMod, and
search over convex sets with containment pruning in robotics (GCS\*). We have
not found them combined for a whole route.

### When one axis can compare turns

Can schedule A reproduce **every** final place and velocity of schedule B?
In free motion with real push discs, positive scalar drags and no intermediate
requirements, it suffices to answer on **one axis**. The replacement may turn
differently. Matching both vectors preserves every subsequent turn under the
same rules. This does not test [one particular endpoint](#can-every-direction-fit-and-the-turn-still-fail)
by projecting it, nor does it preserve a contact during the stretch.

From rest, write (a,b) for the contributions of one full push to place and
speed. For scalar prices p,v the maximum score is Σ |ap + bv|. For horizontal
vector prices P,V it is Σ ‖aP + bV‖. Apply the scalar comparison to
p = P·e and v = V·e and average over unit directions e. Every term becomes
2/π times its vector length. So the same comparison holds for all vector
prices, enough by convexity and separation. The converse takes parallel
prices. For a common nonzero velocity, include the
difference of the two unforced endpoints as another column on B's side,
using the initial speed. Indeed the worst rotation aligns the drift
difference with the prices' weighted sum.

On one axis the endpoint set is a polygon, the sum of the segments
±(a,b). Test only the edge normals of A. The slopes b/a increase in tick
order, so each term changes sign once in a half turn. A single sweep
compares two schedules in linear time. Identical suffixes cancel in the
comparison. They add the same support to both sides and apply the same
invertible map to the incoming prices.

The [integer checks](evaluation/bound/test_timings.py) use runs (.546,.13),
launches (.546,.3274) and air (.91,.026), in (drag, radius) order. Start
at rest and choose runs or twelve-tick jumps. At 36 ticks none of the
118 timings covers another. At 72 ticks 6,062 survive pairwise comparison.
This does not count how many are necessary if several timings can cover
different parts of one set.

The older 625-direction sweep (`study/sets:scratch/convex/domin.py`) loses
even with all 20 survivors together. Run five ticks, jump three times,
run seven ticks and jump twice. Push east for 40 ticks, south for six,
then west for 26. Final x minus 556 times final x velocity exceeds 162.737.
The best of the 20 scores below 161.571. To give each original schedule
one replacement among the 20 requires more than 3.002% and at most 3.003%
extra push on every tick. Run `python evaluation/bound/test_timings.py`
for the full count and upper bound.

**Spend fewer steering choices between contacts.** Share one vector
fraction of the available push throughout each group of consecutive
ticks. Add the group's columns and use the same comparison. On a launch
and eight air moves, the best fixed split into four groups has lengths
1,2,3,3. It reproduces every endpoint with 4.505% extra push. For twelve
moves use 2,3,3,4 and 4.870%. Equivalently, divide all original radii by
these factors before fitting, then use the ordinary radii for the grouped
solution. Each replacement preserves place and velocity exactly, so the
factor applies once however many free stretches meet at prescribed turns.
These are disc results without resets, clipping, rounding or key restrictions.

**One linear conversion works for all the turns.** Write A and B as
two-row matrices of columns, with A spanning the plane. If A covers B,
there is a matrix T with AT = B and every row's sum of absolute values
at most one. Apply T to the two columns of normalized horizontal controls.
The triangle inequality keeps every new push in its disc.

To see existence, charge a nonnegative price cⱼ per unit of absolute
row sum. By linear programming duality the cheapest way to produce
column Bᵢ from the columns of A costs the support h(Bᵢ) of the polygon
{p : |p·Aⱼ| ≤ cⱼ for all j}. Every centrally symmetric polygon centered
at zero is a sum of symmetric segments, one per opposite edge pair,
as follows by walking the edges in angular order. Its support is thus
a sum of absolute linear forms. Applying scalar containment to each
gives Σ h(Bᵢ) ≤ Σ h(Aⱼ) ≤ Σ cⱼ. If no T met all row budgets together,
separating the all-ones vector from the polyhedron of feasible row
budgets would give prices violating this inequality. Those prices
must be nonnegative since budgets can always increase.

## Working backwards

How long does a player at this place and speed still need? The first answer for a
whole course was a clock: ticks left on a grid of places and speeds, from the goal
back. The map below has replaced it. What it taught still holds.

- **Settle place and speed together.** Shakey's older bounds found that separate
  estimates of distance and flight time each take a different imaginary route.
  The clock was off by 3.1 ticks over 382 recorded routes, where the distance
  estimate was off by 14.3.
- **A grid blurs.** Generous landings suit pruning, honest ones suit following. A
  crowd led by widened landing zones steers for places just out of reach and
  falls together. Averaging in a corner nobody can reach, even at 0.04%, turned
  25 ticks into 437.
- **Never let a guess decide alone.** With 3 ticks and a tenth to spare the clock
  still ruled out some moment of 45 of those routes.

## A map that runs backwards

The [map](engine/src/search/ebb.rt) gives the least time left from any place and
speed. With ten million steps it took held-out courses from 4.2% over the best
known times to 1.9%, and with twenty million from 2.1% to 0.4%, in less time.

- **Run it from the goal, not from everywhere.** Movement can be undone: one tick
  back turns `place + s * speed` into `place + (s - 1) / drag * speed`, less the
  push. Starting with players everywhere and counting back from the goal gave 55%
  of the true time left. Undoing gives about 94% along 450 recorded routes.
- **One set of rules serves both ways.** Moving a shape forward and undoing the
  move need the same facts: the sides to be on before and after, the walls that
  stopped it, push and drag.
- **Never start inside a wall.** Shapes reached into walls, where the blocks of the
  wall itself bumped heads. A plain corridor then looked as fast as one with a low
  roof. Giving each stretch of open space its own shape took a tower from 63 to
  its true 72 ticks, and made the size of cells unimportant.
- **Know the top speed at every moment of a jump.** Someone about to land has been
  slowing down for ten ticks. One limit for all left 7% to 15% on the table.
- **A wall beside you is no ceiling.** A jump that pushes without rising needs
  something overhead with room below it.
- **The place where a runner would coast to a stop** is `place + 2.2 * speed`, and
  running keeps it that way. Shapes should know it.
- **A crowd needs variety more than numbers.** Counting players within 0.5 blocks
  as one instead of 0.1 took a crowd of 200 from 49 solved courses in 102 to 92,
  for the same work. Close together they find faster routes, but fewer.
- **Sets may rush when the guide is never too late.** Settings made for the clock
  held them back.
- **Only look where the player can be in time.** A cheap pass from the start tells
  how soon each place can be reached. From there a trip has only so many ticks
  left, and the map need not go back further. This made it 5 to 10 times
  cheaper, 30 times on some courses, and it stays as sharp. We have
  [proved](engine/proofs/Shapes.antt) that it drops nobody who is on time.
- **The same pass tells the top speed of each place.** One limit for all, even the
  true 0.395 on stone, took a course from 159 of its 166 ticks to 134.
- **Do not trust the first route for the length.** It may take twice as long as
  the best, and the map then covers four times too much. A guess of its own, 1.2
  times what the map says of the start, was enough.
- **A map helps even a quick search.** Steering the guess by it halved the time
  lost with a million steps, from 10.5% to 5.4%. Hurry at first: weighing the time
  left eight times found the most routes, and honest weights the fewest. Without
  a route yet, a crowd of the same cost finds far fewer.
- **A change stays local.** After one block came or went, 94% to 100% of the places
  that were there before kept their time. Listing again what is within 2.5 blocks
  gives the same map as starting over.
- **Let the simulator explain odd blocks.** Ladders, water, webs, snow and bubbles
  each have rules of their own. Trying eight sets of keys for a tick and noting
  the push and the drag covered them all in 150 lines. It is not exact. Heights
  have to be merged when nearly the same, or one ladder makes 140,000 places. Never
  merge two that differ by a tick of gravity, or players hover, and never across
  the top of a block.
- **Crouching matters only where a standing player does not fit.** Leaving it out
  everywhere else took two thirds off its cost. Now the map is never too late on
  any tick of the 434 recorded routes without ladders and the like.

Tried and left out:

| Idea | Result |
|---|---|
| Teaching the next crowd where the map was too hopeful | No better than a larger crowd, and worse in the planner |
| Searching with sets only where a route loses time on the map | No gain. Sets cost hundreds of steps each |
| Aiming each player at the angle with the most room | Half again the work for nothing |
| Listing only places that are reached | Same speed, and the rules for height written out a third time |
| Fewer rectangles for solid ground | None were spare |
| Ignoring growth under 0.002 blocks | No fewer steps. Shapes grow for real |
| Larger crowds, or a larger share for them | No gain on 91 maps. They fail where the map is too hopeful |
| Cross-axis `d·p + s1(d·v) + s2(d_⊥·v)` terms in `Span` | Sound (0 lost in 1.1M ticks), but 0% gain on `ebb` and `bound` at +18% CPU. Room cuts only clip `s = 0` and ground drag decays cross-terms fast |

### Why more headings can still miss a turn

On [stair-turn](evaluation/challenges/jumps/basic/stair-turn.course) the player
lands on tick 9, reverses the Z speed on tick 10 and arrives on tick 19.
Move the goal [one block south](evaluation/challenges/jumps/basic/stair-turn-short.course)
and two jumps back to back take 18. Minecraft matched both. The general bound
gave 18 on the harder turn too.

Here is a gap in what a single [span](engine/src/span.rt) can say. Take two
nine-tick jumps from rest in exact arithmetic. Use [stone drag](engine/src/rules.rt)
on ticks 1 and 10, air drag otherwise, free pushes of length at most 0.3275
on takeoff and 0.0261 in air, no clipping or resets.
Measure from the start center. To be over the two blocks before landing,
even allowing 0.800001 along each axis, requires

    11 z₈ + 3 x₁₇ − 5 z₁₇ ≥ 23.799981.

Yet the most is below 23.589. Start with weights (3, −5) on place and zero on
speed. From tick 17 down to 1, add (0, 11) to the place weight at tick 8.
Replace the speed weight by the place weight plus drag times the old speed
weight. Sum its length times the push limit each tick. Each push can point
along its own weight, so this is exact for the free flights.

Even knowing every extreme of `place + s * speed` for every real `s` on the
first flight admits a fictitious player at tick 8 with place (1.37, 1.201)
and speed (0.174, 0.055). Write place and speed as sums of the same eight
vectors in the unit disc, with coefficients aᵢ and bᵢ including push strength.
This player satisfies `|place + s * speed| ≤ Σ |aᵢ + s bᵢ|` at all eight
breaks −aᵢ/bᵢ by over 0.004, and `|speed| ≤ Σ bᵢ`. That suffices by
convexity between breaks and the triangle inequality beyond them.
From there the next nine pushes
at (0.51653, −0.82310) times their respective push limits reach (3.21, −0.21)
to within 0.001 on tick 17. The missing test weighs place and speed in different
directions. This counterexample concerns one unsplit flight.

**A reset changes which weights work.** If the player can discard speed
before tick 9, the maximum for (11, 3, −5) rises to 24.53 in the same model.
The [solver](engine/BOUNDS.md#find-weights-for-a-flight) finds (9, 3, −4)
even allowing a reset after any tick. The [checked bound](engine/BOUNDS.md#when-the-turn-costs-a-tick)
gives 19 including sneak. On the [fork](evaluation/challenges/jumps/basic/stair-fork.course)
the solver finds a different inequality for each side. The straight route
between them lands in thin air. Combining the landing options into one
convex set would admit it.

**A held move keeps speed but costs strength.** Allow arbitrary shortening
on all downward ticks of the 18-tick schedule, with full speed carried
through each hold. Shortening Z on tick 9 alone takes the upper bound on
the (9, 3, −4) score above 21.35, more than the required 21.19984.
But a hold implies sneak and the player has room to crouch on tick 10.
Even allowing sprint, that launch adds at most 0.294. Including this one
consequence brings the [upper bound](engine/BOUNDS.md#what-an-edge-hold-costs)
below 21.187. On the fork even a costless hold cannot save the tick.

The matching upper bound was checked on 256 distinct layouts. Take the
turn or fork, adding (0, 0, 2) to the fork to break its symmetry. Include
or omit each of four groups of stones independently, then use all eight
rotations and reflections.

* (0, 0, 1) and (1, 0, 1)
* (1, 1, 2) and (3, 1, 3)
* (4, 2, −2) on the turn or (6, 2, 0) on the fork
* (0, 1, 2)

Transform the recorded yaw angles along with the course and swap strafe
keys on reflection. Replay with and without sneak on the last tick.
`--verify` closed all 512 gaps at 19 ticks and Minecraft matched all
9,728 ticks. The [lower bound](engine/BOUNDS.md#when-the-turn-costs-a-tick)
covers any number of stones satisfying its layout test. Such a course
need not admit a 19-tick route.

### All two-rise turns with clear takeoffs

For static stone courses with the [specified clearances](engine/BOUNDS.md#when-the-turn-costs-a-tick),
**twelve inequalities decide whether the fastest vertical schedule is
possible**. After scanning the course there are at most 16 choices
for the first support and nine for the last, whatever the map size.
The score bounds cover every key. Every successful case has a replay
with no sneak. This decides 18 ticks only. Failing the test does not
say how long a detour would take, or whether one exists.

The extra position that matters is the one just before the last move.
On [stair-transfer](evaluation/challenges/jumps/basic/stair-transfer.course)
the landing uses (5, 2, 0) and ends on (6, 2, 1). Remove [just the
neighbor](evaluation/challenges/jumps/basic/stair-transfer-bare.course)
and the optimum goes from 18 to 19. The last support has to be within
five rows of spawn. The goal can be six away.

On [stair-late-turn](evaluation/challenges/jumps/basic/stair-late-turn.course)
the neighbor still leaves too much turning. The middle Z coordinate is
−1, the last support has X = 4 and the goal has Z = 3. That gives
4 + 2 × 3 − 3 × (−1) = 13 on the block centers. Granting full air
pushes after an edge hold gives an upper bound of 13.077, too generous.
Remembering that a hold on move 7 or 8 weakens the following air push
brings it below 12.980. A 19-tick replay closes the gap.

To find the list, enumerate small integer weights on these three
positions. Discard any with negative X displacement weights or more
than eight units of total weight on a move. Use a set cover to pick
rows that jointly reject every case the candidate rows can reject.
The optimizer has no role in verification. Each row is checked again
against the tick rules, and each remaining case needs a winning replay.
There may be a shorter list.

The [exhaustive test](engine/src/bounds/flight.rt) covers 316 direct
landings and 108 transfers in their actual orientations. With horizon
18 and a 100,000-step budget, the planner missed 104 transfers when it
aimed at the goal on both moves 17 and 18. Allowing neighboring floor
on 17 solved all 424. Minecraft matched all 7,632 ticks, then all
7,632 again with every allowed cell filled through radius six on all
three layers. The smallest nonzero carried horizontal component in
these routes was over 0.00016, well above the snap threshold.

### What a free hold would buy

Could different weights prove 19 even with a free hold? The
[test](engine/src/tests/bounds.rt) reaches the goal in 18 in that model.
On the stair turn, play the same inputs twice, adding sneak on tick 9
the second time. Both land at the same place with the same speed and
both miss the goal. Neither actually shortens the move.

Now artificially undo just the 0.064739 blocks of Z motion on tick 9,
keeping velocity and every other state variable. Without sneak the
player reaches (3.70220, 0.29764) in X and Z after tick 17, just inside
the goal's footprint, and lands on tick 18. With sneak the weaker launch
leaves the player at (3.52458, 0.59994), short on both axes. Even setting
only the remembered sneak bit in the first player's state costs the win.

Minecraft matched both unedited traces. Repeating the experiment in
Minecraft with `setPos` restoring tick 8's Z after tick 9 also reproduced
both edited outcomes. The edit is allowed only in the relaxation.

### When a wall saves a tick

Put a [chest](evaluation/challenges/jumps/shape/stair-brake.course)
on the middle stone of the [turn](evaluation/challenges/jumps/basic/stair-turn.course).
The 19-tick turn now takes 18. The chest is inset by 1/16, so a player
stopped at Z ≈ 1.7625 still overlaps the floor. On tick 8 the face
kills Z speed but leaves X speed above 0.14. The hard hit costs sprint
on tick 9, the landing, so the player can sprint again for takeoff on
tick 10. The general bound gives 18 with the chest. The 19 without it
uses the [turn bound](engine/BOUNDS.md#when-the-turn-costs-a-tick),
including sneaking. Even a free reset of **both** speeds cannot
explain this improvement in that projection.

- Change tick 7 from coasting to sprinting south. Z and Z speed differ,
  yet the entire player agrees bit for bit after tick 8. Any identical
  future inputs now work equally well in this static world.
- Press back instead. Contact comes a tick later. Now turning to −65°
  on tick 9 loses the sprint jump and −45° keeps it, as the game counts
  that hit as minor. Minecraft matched all four traces with the chest
  and all four without. The [test](engine/src/tests/findings.rt) checks
  the merge and the failure.

**Two walls can erase a whole approach.** On the [spiral](evaluation/challenges/jumps/shape/brake-spiral.course)
alternate X and Z brakes. Keep the recorded first jump. On each of
the next eleven independently change launch yaw by −1°, 0°, 1° or 2°,
leaving the other inputs fixed. All 4,194,304 words finish on tick 108.
At each landing keep one prefix for each distinct [player](engine/src/movement.rt),
including sprint, hard hit and memory. Just 181 nine-tick simulations
cover the family. Minecraft matched the 181 representative prefixes
replayed from spawn (11,457 ticks). The four-million-step search at `d7dff6e`
found no route. The general bound at 600,000 moves gives 89, so the
time is open.

The first chest fixes one coordinate and its speed. On the next rise
those are the initial conditions **along** the next chest. If that
motion is independent of the approach and the next impact fixes the
other axis, nothing horizontal remains from before the two hits.
On rises 4 through 11 the current launch choice alone determines the
full landing state. Without a chest on rise 12 there are sixteen states.

**Why eight states on rise 3?** Change just the second launch from −140°
to −139° and keep the third at 130°. On tick 22 both hit the next
chest. Every bit of motion agrees. Only the −140° approach counts as a
hard hit. That player loses sprint on tick 23 and lands at X ≈ 1.216
instead of 1.199. The fourth landing erases the difference again.

**In a projection two arrivals per wall suffice.** Start at rest. Fix
the ticks, nonnegative drags and push limits of every leg. Choose one
wall per leg. It extends forever and stops the player on contact, even
at equality, zeroing just normal speed. Early hits are allowed. Require
contact within an interval along that wall at the end of the leg.
The next wall is perpendicular, with the entire interval on its approach
side. No other obstacles, rounding, speed cutoffs or changes to sprint.
Each normal push can be reflected independently without changing its
tangent component.

Write p,v for place and speed along the old wall. They now point along
the new normal. Orient this axis towards the new wall at c. In free
flight the end coordinate is

    p + A v + Σ aᵢ uᵢ,

where A is the displacement from one unit of incoming speed and aᵢ ≥ 0
are the [displacement coefficients](#only-two-turns-feel-each-push).
For fixed tangent pushes, reflect all normal pushes towards the wall.
This can only increase free displacement. Clipping cannot increase it
since a hit removes speed towards the wall and never extends the move.
Conversely, if the reflected free endpoint reaches c, the player hits
by the deadline and stays there.
Tangent motion starts at the old face with zero speed and is unchanged.

Thus every feasible choice of tangent pushes survives replacing the
arrival by one maximizing p + A v. Keep the minimum too for walls on
the other side. These are actual histories, even for a disconnected set
of arrivals. With b walls per stage and m precomputed local words per
leg, [the rational search](evaluation/bound/walls.py) takes O(b²m)
comparisons per stage. [Tests](evaluation/bound/test_walls.py) compare
against direct tick enumeration including both signs of every normal
push. The argument also applies to continuous push discs. It gives no
pruning rule for a finite chest that the player can pass beside.

**Search the strip under the wall.** The map drops a stone if its
center is covered. When a narrower shape sits on the stone, aim at
the shape's center, subtracting the drift from incoming velocity up
to the move before landing. On the landing move push along whatever
speed survived the hit. The [jump search](engine/src/search/legs.rt)
ranks these attempts by one jump per remaining rise. Actual ticks
decide which ledges hold. On the spiral it finds 108 at step 845.
Ranking by the map's cost from the obstructed center instead missed
the spiral even at four million steps.

Try 24 random climbs each of 3, 6, 12 and 24 rises. Start with offset
(±1, ±2) in random axis order. Thereafter choose (±2, ±2) uniformly
subject to a dot product at most 2 with the last offset and avoiding
the last three columns. Put a chest, a lantern or an oak fence on every
intermediate stone, using the same shape throughout a climb. With
Python Random(7511), keeping just the 261 distinct layouts, completions
rose from 4 to 170 at 20,000 steps and from 28 to 190 at 100,000.
One previously found route got longer at the smaller budget and six at
the larger one.

On 64 fresh climbs each of 4, 8 and 16 rises, choose offsets of squared
length 4, 5 or 8 uniformly, avoiding the last three columns, and choose
the shape anew at each intermediate stone (Random(15271)). At 20,000
steps the old planner finished 3 of 192. The new one finished 60, 31
and 0 respectively. Minecraft 26.4.1 matched all 503 successful runs
across the two experiments, counting repeats.

Trying the same tactic above the goal height cost 13 ticks on
[Blue Parkour](evaluation/challenges/mixed/blue-parkour-stride-void-26-2/1.course)
at 20,000 steps. There is no ascent left to price there. Skipping
those proposals restored 63 ticks at 20,000 steps and 58 at four
million. On [LC Bonus 9](evaluation/challenges/mixed/lc-bonus-9/2.course)
the combined planner found 27 at step 2,120, down from 28. Minecraft
matched. Against `d7dff6e` with all six new challenges included,
completions rose from 349 to 351 of 465 at 20,000 steps and from 440
to 441 at four million. Both gains at the lower budget were on the two
chest courses. At four million only the spiral was new.

### Around two faces of one cube

A single cube can erase **both** horizontal coordinates and speeds in
two moves and still send the player forward at 0.155 blocks per tick.
Put floor at (0,0,0) and (1,0,0), a cube at (2,1,0) and the goal at
(4,0,1). Start on the first stone. Replace a with 42, 43, 44, 45 or 46.

    wr-a,wr,wr,wr,wr-85,wr,wr-62,wrj-120,wr-90,wr,wr,wr,wr,wr,wr,wr,wr,wr,wr

On tick 7 height resolves while the player is still over floor. X
goes first and stops at 1.7. Z then slides past 1.3, clear of the
same cube. The player is grounded over air. The clipped move points
within 8° of the keys, so the jump on tick 8 keeps its sprint push.

Now **X must go first again**. Write e for the distance past the
corner and v for the speed along Z. The launch adds (u, −w). Aim for

    e < w − v < u.

Leave margin for the hit tolerance. X enters the span of the cube,
then Z hits the other face. This fixes Z at 1.3 and its speed at
zero. X started from the first face with zero speed and gets the
whole u. At −120° the two pushes are about 0.284 and 0.164. All five
[replays](evaluation/bound/test_corners.py) agree bit for bit after
launch, including the hard hit on the second face, and finish on 19.
At −141° all five still merge and finish. At −142° Z goes first, X
hits the original face again and all five miss. Change a to 41 and
the player has left the floor too early. At 47 the first hit is hard.

To find such a move, work back from the corner. For a chosen facing
on landing, aim to stop on the first face with the clipped displacement
along that facing. Try two constant headings in flight, varying the
switch tick. Keep some room on both sides of the inequality above
and check that the first move into the wall wins the axis order too.

**Two paths can meet after a turn.** Put three-high posts on the even,
even squares of a grid and floor stones wherever just one coordinate
is odd. Leave the origin free for the start. Name an opening by the
odd, odd square c in its center. On launch around the post at
c − f − s, remember just the cardinal direction f of the surviving
speed and the perpendicular direction s pointing out past the corner.
The [two flights](evaluation/bound/corners.py) take twelve ticks each,
including the next launch. Straight goes to (c + 2f, f, −s) and a
turn goes to (c + 2s, s, f). Each needs a post at the new corner and
a floor stone immediately before it along the new forward direction.

From (3,1) facing east with south to the side, go straight twice and
turn twice, or turn twice and go straight twice. On tick 55 the two
approaches slide off the same post. Vary the last steering angle of
each flight independently by any integer from −5° to 5°. There are
22 distinct landings on tick 55 and **one departure on tick 56**.
All 2 × 11⁴ words reach (9,3) on tick 67. Just 22 replays suffice.
Hold each offset fixed throughout each path and check that every
launch on that path gives the same full player for all offsets.
That permits a fresh choice at the next landing in this static world.

**Missing posts and floors.** The offline search tries all eight
orientations from spawn and searches this graph in order of time.
Each post gives at most eight departures with two exits each. Only
a full replay accepts a route. A missing path says nothing about
other jumps. In [garden](evaluation/bound/test_corners.py) drop each
post and floor independently with probability 0.10 or 0.15. Aim at
(23,23) or (47,47). Use seeds 0–31 for development and 100–131 for
each of the four fresh sets.

On those 128 fresh layouts the graph finished 96. The regular planner
at `f52d385` with 100,000 steps finished 124, including 93 in common.
On those 93 the graph took 40,851 ticks against 21,442. The graph
uses separate Python work and a replay, with no step calibration.
This is a way to get repeatable departures. The ordinary search can
skip many of the stops.

On all 96 routes, vary the yaw of every intermediate landing after
the run-up as above. All 3,368 launches after those landings agreed
across all eleven offsets, so even on the longest route all 11⁵⁸
choices give the same finish. These are sampled angles and layouts,
without a claim about arbitrary translations, other contacts or
changes to the launch itself. Minecraft 26.4.1 matched the 21 single
cube replays, 22 paths around the grid and 1,056 routes with missing
posts and floors, 466,513 ticks in all.

### Three landings can disagree even when every pair works

On the [weave](evaluation/challenges/jumps/basic/stair-weave.course), try
launches on ticks 1, 10 and 19 from rest. Use the same horizontal projection
as the turn proof, with full speed resets allowed. To overlap the blocks
at (2, 2), (4, 0) and (8, 3) just before landing requires

    2 z₈ − 2 z₁₇ + x₂₆ + z₂₆ ≥ 10.19994.

The [integer check](evaluation/bound/separate.py) gives at most 9.668.
There is a simple reason resets cannot help these particular weights.
The displacements in the three stretches earn (1, 1), (1, −1), (1, 1).
Each dot product is nonnegative. Each push earns a sum of those directions
with positive drag factors. A reset cuts terms from the sum, which can
only shorten it.

Drop any checkpoint and the other two fit, even without resets.
The [test](evaluation/bound/test_separate.py) gives three sets of rational
pushes. The launch times stay fixed even when a landing requirement is
dropped. These are trajectories in the relaxation. They say nothing about
a player's ability to jump from empty space.

One running tick before the first jump lets a real player finish in 28.
Move the goal [one block west](evaluation/challenges/jumps/basic/stair-weave-short.course)
and 27 works. The [planner](engine/src/search/approach.rt) chooses the
ledges and fits all the headings together, trying the running tick at
each takeoff. It found 28 after 3,194 steps where the previous search
found 29 in 40 million. The inequality rules out one projected schedule.
The general bound still leaves a tick open at 600,000 moves.

At 20,000 steps this helped beyond the example. Take three successive
rises of one block. Vary the horizontal offsets of the first jump over
{1, 2} × {1, 2}, the second over {2, 3} × {−3, −2, −1, 0} and the third
over {2, 3, 4} × {0, 1, 2, 3}. Of these 384 layouts, the planner solved
369 against 352 before, keeping every previous solve. On the common 352,
138 routes got shorter and 15 longer. Spending some of the budget on
the fastest schedules leaves less for other approaches. Minecraft matched
all 369 routes, tick for tick.

### How far can a landing matter?

On the [six-step slalom](evaluation/challenges/jumps/chain/stair-slalom.course)
every five of the six checkpoints fit. All six together require

    11 z₈ − 7 z₁₇ + 7 z₂₆ − 10 z₃₅ + 6 z₄₄ + 4 x₅₃ ≥ 85.99955.

The same [integer check and rational witnesses](evaluation/bound/test_separate.py)
give at most 85.969 even with resets, and verify every deletion with no
resets. Launch every nine ticks from tick 1 throughout. The recorded routes take
[54 ticks](evaluation/challenges/jumps/chain/stair-slalom-short.course)
with the goal one block nearer and 55 with a running start on the longer
one. These are replay times. The inequality only rules out the specified
horizontal schedule.

Short conflicts do explain many misses. On the 384 layouts above, with
these same launch times, a single checkpoint excluded 20 schedules,
a pair excluded 50 more and a triple another 24. For 18 of the triples
we also found rational pushes meeting each pair. Constant fractions of
the available push in each stretch sufficed for all three on 264 layouts.
The remaining 26 were
[resolved later](#can-every-direction-fit-and-the-turn-still-fail).

**There is no fixed window for arbitrary rectangles.** Here is a construction
in the disc model from rest, with positive drags and push radii. Pick any
number of checkpoints at increasing ticks. Score x at the first, z at the
second, x at the third and so on. Maximize the sum. Each push points along
the sum of its contributions to the scores. Resets can only shrink these
nonnegative coefficients, so the maximum needs none.

Require each score to beat its value there by a common small ε. The sum
forbids it. Yet omit any one requirement and the rest fit. Vary the heading
at each checkpoint tick. The matrix of score derivatives is lower triangular.
Each diagonal entry except the last is nonzero, since that push also serves
the next axis. Its rank is exactly one less than the number of scores, as
each column sums to zero at the maximum. Thus some change of headings
increases every retained score to first order, losing the sum of those gains
at the omitted one. A small step works, and we can take the smallest margin
over the finitely many omissions. Make each required face part of a box with
the other faces slack. This uses freely placed faces. The six-step example
shows how far the effect can go on integer blocks.

### What a free stretch can forget

Fix the tick schedule. In each horizontal axis, move by speed plus push,
then multiply that move by the drag. Ignore rounding, clipping and resets.

- **Two pushes can repair a particular continuation.** For incoming errors
  x in place and v in speed, change the next two pushes by −x−v and kx,
  with k the first drag. Place agrees after one tick, speed after two.
  This is enough when both new pushes fit and the first move stays clear.
  It gives no uniform tolerance at full thrust. Even with identical motion,
  [the last wall hit](engine/src/tests/findings.rt) can change the next jump.
- **At most two pushes need be weak.** Write the final place and speed as
  constants plus sums of pushes with respective coefficients aᵢ and bᵢ.
  With positive drags bᵢ is positive and aᵢ/bᵢ strictly decreases, since
  aᵢ = 1 + kᵢ aᵢ₊₁ and bᵢ = kᵢ bᵢ₊₁. For any three interior pushes, take
  the cross product of the two rows of three coefficients. Move each push
  along a common direction by its signed share until one reaches its rim.
  Repeat. The [checked identities](engine/proofs/Shapes.antt) cover the
  repair and the unchanged sums. The count is sharp. From rest,
  returning to rest at the start in two ticks requires two zero pushes. Split
  at each checkpoint to preserve any intermediate landings.

There is a way to get the same structure while solving. Among trajectories
with the desired endpoint, maximize the sum of positions along a fixed unit
direction e. The set of (final place, final speed, sum) is compact and convex.
The maximizing point lies on its boundary, so it has a nonzero supporting
normal (P, V, c). Each push independently maximizes its dot product with
its own weight qᵢ. Displacement j earns P plus the reward for the remaining
positions including j. Push i contributes bᵢ/bⱼ to that displacement for
j ≥ i. For n ticks,

    qᵢ / bᵢ = V + Σⱼ₌ᵢ…ₙ (P + c (n − j + 1) e) / bⱼ.

Only zero weights allow weak pushes. Three zeros would give two disjoint
intervals where the weighted average of P + c (n − j + 1) e vanishes.
The two averages of j differ, forcing c, P and then V to vanish. With a
plain endpoint objective (c = 0) there is at most one zero, and headings
follow the line V + (aᵢ/bᵢ) P in order. At such a maximum every infinitesimal
turn has zero first-order effect along the supporting normal. Even many
angles need not give four independent ways to correct the endpoint.

**How much carries over to keys?** Take the 146 routes of 27 ticks found
on the three-rise grid with 20,000 steps at `6c85bae`. Turn the first view
by ±0.01°, keeping the 199 runs with the same ground, sprint, wall and memory
flags on tick 9. The unchanged suffix still worked 96 times. Keeping the keys
and pointing the next two pushes at the original next positions worked 145
times, gaining 61 and losing 12. None restored the exact state by tick 11.
At ±1° the same correction reduced successes from 80 to 64 of 182. Fitting
four angles twice by least squares, dropping singular values below 0.001
of the largest, gave 145 and 49 successes respectively.
Use a repair as a candidate and replay it. Never discard one arrival just
because another is nearby.

### Four numbers for a free stretch, even with fixed push lengths

Suppose the keys fix the length of every push in advance. Keep positive
scalar drags and continuous headings. Omit zero pushes from the choices.
Without walls, resets, rounding or intermediate requirements, **every
reachable pair of final position and velocity** has a representative of
this form.

1. Point east for some prefix, possibly empty. Choose one heading freely.
2. For the remaining pushes follow the line V + (aᵢ/bᵢ) P above, reversing
   at most three individual headings. If the line hits zero there is one
   free heading there.

A boundary endpoint needs only step 2. Apart from reversals, the headings
sweep monotonically through less than half a turn if the line misses
the origin. A line through the origin can switch sides. The prefix length
and reversal indices are discrete choices. The scale of (P,V) is immaterial,
leaving three real parameters plus the one heading. In the zero case P and
the zero index fix V, so the extra heading fits the same budget.

**Why three reversals?** Write F for the four endpoint coordinates as a
function of all headings. First aim at a point y outside the reachable
set. At a closest trajectory the residual (P,V) = y − F is nonzero.
Turning any one push uᵢ infinitesimally gives zero first derivative of
squared distance. Thus uᵢ is parallel or antiparallel to qᵢ = aᵢ P + bᵢ V
unless qᵢ vanishes. All derivative columns lie in the three-dimensional
space perpendicular to the residual. Four antiparallel pushes would
therefore admit a nonzero simultaneous turn h supported on those four
with DF h = 0. The second derivative of half the squared distance is

    ‖DF h‖² + Σᵢ (qᵢ · uᵢ) hᵢ² < 0,

impossible at a minimum. Approach any boundary point from outside.
Compactness gives a subsequence with convergent headings and unit
residuals and the same reversal indices. The endpoints converge to the
boundary point, and at most one limiting price vanishes by the strict
ordering of aᵢ/bᵢ. This argument works even on the inside of a hole.

For an interior target, fix as many initial pushes east as still allow
it. If all fit, we are done. Otherwise the feasible angles of the next
push form a nonempty closed proper subset of the circle. Pick a boundary
angle. The endpoint still required from the suffix must be on its
boundary too, since an interior point would allow nearby angles. Apply
step 2 to the suffix. Four real parameters can actually be necessary
for a finite collection of smooth formulas. With four pushes, point two
east and two north. The four derivative columns are independent by the
same strict ordering, so the endpoints contain an open set. Smooth
families of lower dimension have zero four-dimensional volume.

This preserves the endpoint of a given duration, including one chosen by
a fastest route. It need not preserve the way past a corner, or even keep
the player above the speed cutoff.

### When continuous steering gives real keys

On the [256-rise slalom](#four-headings-on-a-staircase), change just
the sixth heading per rise by +0.502 sine-table steps on odd rises
and −0.498 on even ones. The continuous path still clears each required
landing edge by over 0.00036 blocks. Rounding independently misses rise
70 on tick 630. **Keep every key fixed and correct just two angles per
rise** and the greatest horizontal error over 2,304 ticks is 0.0000182
blocks, rounded up. Minecraft 26.4.1 matched both traces through the
finish and the miss respectively. The controller reads the real state
once per rise. It does no search.

**Track one vector.** Fix the schedule on dry stone, including which
ticks start grounded. Require room for the whole error tube to keep the
same jumps, vertical contacts and free horizontal moves. No sneaking,
edge holds, horizontal clips or other changes of movement rules. Write
k for drag, u for the reference push. The reference moves by v + u and
keeps k(v + u), without resets. Compute weights backwards by

    w = 1 + k w′,      D = e + w f,

where primes mean next tick and e,f are actual minus reference horizontal
place and speed **before** the cutoff. Use terminal weight zero or the
periodic solution on a repeating schedule. Thus w is the remaining
distance from one unit of push. Let the actual move be speed minus
cutoff loss c plus push a. Allow extra errors ξ in position and ν in
outgoing speed, with |ξ| + w′|ν| ≤ η. Direct substitution gives

    D′ = D + w(a − u − c) + ξ + w′ν,
    e′ = (1 − 1/w)e + D′/w + (1 − 1/w)ξ − (w′/w)ν.

Starting together, a uniform bound H on |D| gives |e| ≤ H + max(w)η
by convex averaging. The speed error before a move is at most
(H + |e|)/w. These are bounds at **every tick**, independent of duration.

**Two angles suffice with a regular turn.** Use pushes on legal circles
of radii r, keeping the keys fixed. Require speed clear of the cutoff
by the speed error above, or an identical zero start. In every block
choose two pushes whose headings differ by θ with |sin θ| ≥ s > 0.
Let Aᵢ = wᵢ rᵢ. At block entry with |D| ≤ B, express −D in the two
unit tangent directions. Each signed component has magnitude ≤ B/s.
Divide by the corresponding A to get the two turns in radians. They
cancel D to first order. Between the two turns just one component
remains. Rotating by t differs from the tangent prediction by at most
t²/2 on the unit circle, by integrating the second derivative twice.

Allow push error ε r from rounding each heading. The entry bound repeats
if each block satisfies

    ε Σ A + (#ticks) η + (B/s)² (1/Aᵢ + 1/Aⱼ)/2 ≤ B.

Then H = B/s + B works even inside blocks. An off-circle reference can
also use this test by adding Σ w |radius error| on the left and using
the chosen legal radii in A. A nearly straight route may fail this test.

For the slalom, use the actual drag constants and nominal full radii
from [sets](engine/src/sets.rt), sprint forward on launch and sprint
diagonally in air. Turn moves 5 and 9 of each rise. Take s = 0.99,
B = 0.00017, η = 0.0000002 and ε = 0.0000481. Aim at the nearest of
65,536 table indices with a small view angle. Half a step costs under
0.00004794 and rounding both sine values costs under 0.00000005 in norm.
The [test](evaluation/bound/test_shadow.py) checks the budget with
rational arithmetic. This gives a position tube of **0.000345** for
any number of such rises. It checks speeds and overlaps numerically on
the 256-rise reference. The error allowances and contact conditions are
hypotheses, not a formal verification of Minecraft. In particular the
game can skip a tiny move on vertical impact, outside this small η.

**Arbitrary disc pushes with reserve.** Even without regular turns
there is a coarser construction. Measure c first. Aim along

    t = u + c − D/w

with the nearest legal radius. Use zero, backward diagonal to cancel
sprint, sprint diagonal, and on launch also sprint straight. The next
|D| is at most

    max(w g, |D| + w (|c| − slack)) + w ε R + η,

where R is the largest radius, slack = R − |u| and g is half the
largest gap between successive radii. Inside the disc the radial miss
is at most g. Beyond it the excess is at most |D|/w + |c| − slack.
Thus slack ≥ |c| + ε R + η/w suffices, with H = max(w g + w ε R + η).
One can also run the recurrence itself when slack varies.

On stone, w < 7.067 on ground and < 11.112 in air. Half-gaps are below
0.103035 and 0.014 respectively. Even allowing η = 0.000317 for tiny
skipped moves and |c| ≤ 0.003001 every tick, a push reserve of 0.00334
gives a position tube of **0.735 blocks**. Wide open routes can use this.
It says little about a narrow landing. Neither construction decides
which schedule to try or gives a pruning rule on failure.

**Clearance alone cannot save a straight run.** From rest on uninterrupted
flat stone, fix running ticks without jumps. Let R be the nominal
diagonal sprint radius and point along the unit vector proportional to
(990054839, −140681969). The [Minecraft check](evaluation/vanilla/Shadow.java)
tries all finite binary32 radian magnitudes, both signs and both strafe
keys, including huge views. Maximum projected push divided by R is
0.9999999632298041. The last digits are numerical. Even 0.999999965
leaves room for binary64 arithmetic. Single keys and walking are weaker.

A continuous push of 0.999999999 R each tick therefore gains over
4 × 10⁻⁹ blocks per tick even before crediting carried speed. Indeed
the upper bound on real projected speed starts at zero, adds the
projected cap and multiplies by k each tick. Resetting to zero cannot
beat this nonnegative bound. Snapping a tiny axis to zero cannot either.
On tick t the unrestricted move norm is at most 1.000001 R times
1 + k + … + kᵗ⁻¹, and either axis alone projects by less than 0.991.
Within ±30 million the final coordinate additions can return less than
2.2 × 10⁻⁹ per tick in projection. Thus even the nominal disc with a
tiny positive inset admits **linear drift**. Unbounded loss refers to
the indefinitely extended recurrence. Minecraft has a world border,
and changing the jump schedule is a different comparison.

To reproduce with a built plan binary and the classpath prepared by
`./stride vanilla`, run from the project root:

```sh
plan=$PWD/scratch/bazel-bin/evaluation/plan/plan
python evaluation/bound/test_shadow.py "$plan" >scratch/shadow.course
python evaluation/bound/test_shadow.py "$plan" --naive >scratch/naive.txt
(cd scratch/vanilla/26.4.1 &&
  /usr/lib/jvm/java-25-openjdk/bin/java -cp "classes:$(cut -f3 artifacts | paste -sd: -)" \
  com.nettarion.stride.oracle.Shadow "$plan" ../../shadow.course ../../naive.txt)
```

### Can one steering calculation handle mazes and drops?

Given the ticks and faces to use, try [the same fit](evaluation/bound/contact_fit.py)
on a sprint, a jump around a wall or a fall through two holes.
Constrain position before landing, before hitting a roof and on
passing a wall. One extra condition matters. Minecraft moves the
longer horizontal component first. A tick can start clear of the
wall on X and end clear on Z if Z moves first. Require the signed
Z displacement to exceed both signs of the X displacement. Swap
axes for the other order. Allow .0001 extra to steer away from ties.

Fit a free push at full strength on each move. Add squared misses
of the position and displacement limits. The derivative with respect
to each displacement includes all later position derivatives, a
backward sum. Add the ordering derivatives there, then carry the
sum back through drag and project onto the tangent of the push.
Each value and gradient evaluation costs linear work and space in
the moves and limits. A first experiment built a dense matrix of
the effect of every turn on every limit. Both versions gave 236
finishes here. Rounding changed individual fits.

Run `OPENBLAS_NUM_THREADS=1 python evaluation/bound/contact_fit.py`
after building the planner. At `49dd90c`, 252 open static stone
records passed the filters, including at most 240 ticks, standing
pose, consistent free horizontal drag and identifiable supports.
Use their timing, nearby walls and choice of faces, discarding the
headings. Try the same four initial bends in each experiment.
Requiring the same face to stay clear throughout a move gave 222
finishes. Allowing an ordered turn gained 14 and lost none. All
six mazes and all 28 eligible neo jumps finished. This measures
steering given those discrete choices. It leaves their discovery
and the cost of searching for them open.

For a separate test start at rest on a block at height 319, jump,
pass through one-block openings at (−4,200,17) and (3,50,26) and
land on (4,−64,35). Use the vertical arc alone to time the two
openings. With damage off the fit finished in 151 ticks without
a recorded route. The planner found no finish in four million
steps. Minecraft 26.4.1 matched the drop and all 236 refitted
routes, 12,917 ticks in total.

### Fitting the headings of a whole chain

The [planner](engine/src/search/approach/shadow.rt) can now construct a
continuous path with legal push lengths. On
[rolling rods](evaluation/challenges/jumps/chain/rolling-rods.course)
it takes 345 ticks to turn through 32 jumps of changing height, first
found at step 2,448. At 20,000 steps the previous planner took 377 ticks.
There is no claim that the player must visit every rod.

**Fit angles, then correct two.** Try the floors in order on the longer
axis, jumping immediately each time. Aim inside each landing box one
move before contact. On a rise, also stay outside one face until the
feet clear the top. Without that constraint even a perfect fit through
the boxes can lose all its forward speed on the second move.

Start each jump with two different directions. Linearize each push
around its current heading, so its change is a scalar times the tangent.
Penalize missed targets and large turns by squared distance and squared
angle. Eliminating the last angle leaves a quadratic in the four incoming
position and velocity coordinates. Repeat back to the start, then play
the turns forward, restoring full strength after each turn and accounting
for that change in all later turns. This is iterative linear quadratic
control. Each pass costs linear time in the number of ticks. A cap of 24
passes limits the work. It need not converge.

For replay use the [weighted error](#when-continuous-steering-gives-real-keys)
with zero terminal weight. Pair the launch with the air push giving the
largest absolute determinant of the weighted tangents. Cap the air turn
at 0.001 radians and use the launch to cancel the remaining error along
its tangent. This prevents nearly parallel pushes from calling for two
large turns in opposite directions.

**What did feedback buy?** At a planner limit of 500,000 steps the
fit could use up to 100,000. It found 477 continuous lines on 481
courses. Replay each line four ways, keeping the reference fixed
throughout. This isolates the tracker's input choice from its window
solves.

| How to turn the reference into inputs | Finished |
| --- | ---: |
| Aim at the next position with the tracker's choice of keys | 183 |
| Aim at the next position with fixed keys | 189 |
| Round each heading independently | 476 |
| Correct two headings per jump | 477 |

The one miss from rounding alone was the 256-rise slalom. The more
general gain was precision. The largest horizontal error on a
successful replay fell from 0.00848 blocks with independent rounding
to 0.000252 with feedback, rounded up. Minecraft 26.4.1 matched all
540,269 ticks of the 477 corrected routes. These are measurements,
without a guarantee on clearance, conditioning or speed resets.

**What did the planner gain?** Compare with `a3de44b` on those same
courses. Count a finish as on time if it takes at most the sum of
the scheduled flight times, including each landing move. This is a
target, since the game can let us skip a landing.

| Courses | Planner steps | Finishes before → after | On time before → after |
| --- | ---: | ---: | ---: |
| All 481 | 100,000 | 451 → 455 | 162 → 444 |
| All 121 with 256 jumps | 200,000 | 91 → 121 | 10 → 121 |

At 100,000 steps 279 common finishes got shorter and none longer.
Letting a fit displace the ordinary jump search had cost eleven
shortcuts on the 96 mixed-height stone courses. Keep looking for skips.
At four million steps the short rod slalom went from 93 to 90 ticks.
Solves were unchanged at 426/482 on the original open set and 114/130
held out. The order of supports on a crowded map is
still a problem. The real-map chains stayed at 30/69 and long at 2/6.

**Reproduce the sample.** Include the 256-rise slalom and 24 courses at
each length in each of five families. Start at the origin. Use stone
except on rod climbs, where rises five through the penultimate rise
are upright end rods. Use Python Random and inclusive randint.

- Extend the [overlap experiment](#solving-a-long-climb-in-short-stretches)
  with lengths 128 and 256, keeping 32, 64, 128 and 256. Alternate z
  increments from −2 through 0 on even rises and 0 through 2 on odd
  rises after the first.
- At each of 16, 64, 128 and 256 jumps restart Random(379). For each
  trial first draw a rod climb advancing two along x and one up, with
  the first z step 1 and the others from −2 through 2. Then draw a stone
  chain with rise from −1 through 1 followed by z step from −2 through
  2 on every jump. Advance along x by two on the first jump and by
  three minus the rise thereafter.
- At each of 32, 64, 128 and 256 rises use seeds 0 through 23 for two
  further rod climbs, restarting for each. Start as on the random rod
  climb. After the first rise, one repeats eight drawn z steps from −2
  through 2. The other alternates negative and positive z steps of
  magnitude two, replacing the magnitude by randint(1,2) whenever
  randrange(4) is zero.

### Jumping three times from one stone

On [LC Rank VIII 4](evaluation/challenges/maps/lc-rank-viii/4.course)
the [contact experiment](evaluation/bound/sequences.py) found 40 ticks
from the blocks alone. It chose the raised stone just ahead, then went
left around the wall and back right to the goal. The feet hit the raised
stone on ticks 7, 10 and 13. At the end of tick 12 the center was at
(−0.29759, −1.29787), barely over its corner. By the end of tick 13 it
was outside both edges, still grounded and ready to jump. Turn just the
tick 11 launch by −0.5° and x misses the stone. At +1° z misses it.

**Choose the contacts.** Guess the ceiling above each takeoff continues
to the head hit. With two blocks of room, the feet rise 0.2 and fall
back in two more moves. In free horizontal motion the three moves at
full sprint with a common heading carry speed v to

    0.91² × 0.546 (v + 0.3274) + (0.91 + 0.91²) × 0.026.

At the fixed point that gives 1.465 blocks per jump, rounded. Price
edges between exposed stones by flight time, charging extra where that
speed falls short between centers. On the cheapest path, fill the
shortfall under a low ceiling with more jumps from the same stone.
Here the drop from the raised stone takes seven ticks. The centers are
4.472 blocks apart and the nominal reach between pre-landing footprints
is 2.965. That suggests two extra jumps. The search can add and remove
repeats, using runs where the roof is higher. It added two running
moves on the stone to the left.

**Fit the whole line.** Give each jump one heading at launch and one
for the rest of the flight. Sum the geometric series for displacement
and exit velocity. Each footprint needed for a contact or wall now
has a row of coefficients on unit heading vectors. Fit all angles at
once by minimizing squared misses of the boxes, choosing the least
costly side of each wall at every iteration. Try a weaker first jump
too. Only replay accepts the rounded keys. The fit ignores speed resets
and clipping, uses a dense matrix and can settle at a bad turn.

All eight rotations and reflections took 40 ticks, each with 13 fits
and one replay. The [generated chains](evaluation/bound/test_sequences.py)
all took one fit and one replay. Use 16, 64 and 128 gaps, seeds 0 to 3
and (spacing, roof y) of (2, 3), (3, 4) and (3, 5). On the longest low
chains that is 256 three-tick jumps. With the same one-fit budget,
charging four ticks per block of shortfall instead of a flight per
0.8 blocks lost all twelve high-roof cases at y = 5 by skipping supports.

At 16 fits per course only 10 of 51 open maps finished. The first
choice of distinct supports is final and a changing roof can spoil the
timing. Minecraft 26.4.1 matched all 25,454 ticks of the 54 finishes
above, counting the original LC section twice, and the two missed
landings. A fit can take up to 180 L-BFGS iterations, so these counts
cannot be compared to planner steps. The planner now uses a related fit.

### Choosing where to land

On the 51 open maps the [offline fit](evaluation/bound/sequences.py)
went from 10 to 33 finishes at 16 fits per map. It now prices a jump
by how far the player must shift the line between supports to miss
the walls. Each move forbids rectangles of shifts. Subtract all of
them from the same square of possible offsets. On a jump from (0, 0)
to (4, 1), high blocks at (1, 0) and (3, 1) each leave room, but
require incompatible shifts. This is a penalty only. A curved path
could still work. The experiment also tries run-ups earlier and only
fits nearby walls.

The [planner](engine/src/search/approach/shadow/contacts.rt) uses
the same idea to pick supports and the existing backward steering
pass to fit each tick. It ignores roofs as landing sites when a
missing level prevents climbing onto them. A search from scratch on
all eight orientations of LC Rank VIII 4 took 40 ticks in 5,577 to
5,977 steps. Letting the fit go first everywhere lost three maps
at 20,000 steps. Trying it early under a low ceiling or on a climb
under a higher one, and after the guess elsewhere, gave these counts.

| Steps | Previous planner | With contact selection |
|---:|---:|---:|
| 20,000 | 34 | 35 |
| 100,000 | 45 | 46 |
| 400,000 | 50 | 51 |
| 4,000,000 | 50 | 51 |

**A spare fraction of a jump carries over.** On a level chain under
a two-block ceiling, the first footprint before landing is at most
about 0.532 blocks from rest. The next strides approach 1.465. Each
shortfall is about 0.452 times the preceding one. Carry the distance left on
each stone to the next gap. Check the distance from spawn as well.
After three diagonal gaps to (6, 3), five jumps can cover 5.654
blocks before landing. With the fit's 0.04 inset, the nearest point
is (5.24, 2.24), over 5.69 blocks away. Checking each axis separately
misses this.

Use [chain](evaluation/bound/test_sequences.py) with 128 gaps,
spacing 2, roof 3 and seeds 4 through 67. At 100,000 steps the
previous planner averaged 618.59 ticks. All 64 new first routes
took 579, the [projected minimum](engine/BOUNDS.md#a-row-under-a-low-ceiling)
for short jumps alone. On eight the planner then saved one tick by
running across the last gap. A run can use the floor at either end.

**Choose runs and jumps together.** On a straight row, letting a
player give up position without losing speed makes the fastest
timing cheap to find. To recover real inputs, [turn earlier pushes](engine/src/search/approach/shadow/rhythm.rt)
wherever the player would overshoot a stone. The earlier a push
turns, the less exit speed it costs per block of correction. Choose
the sign to bring the player back towards the center line.

| Gaps | Previous at 100,000 steps | New | Projected lower bound |
|---:|---:|---:|---:|
| 16 | 73 | 70 | 70 |
| 64 | 289 | 278 | 278 |
| 128 | 577 | 555 | 555 |

The [128-gap row](evaluation/challenges/jumps/ceiling/row.course)
took 16,307 steps. At four million the previous planner took 575
ticks. Minecraft 26.4.1 matched all 68,967 ticks of 153 replays,
including the three rows, the 64 fresh chains, the original 36
chains, all eight orientations, nine improved endings and the 33
offline finishes. The bound is conditional on the projection.

### What two numbers can carry around a bend

On a level chain under a two-block roof, progress and speed suffice
to [bound the time](engine/BOUNDS.md#turning-the-progress-axis) even
when one global direction would lose half the route. Give each stone
its own progress axis and offset. Check that no pair of contacts earns
more progress than the distance between them. This lets the straight
calculation work on the union of the resulting intervals. Two arms of
64 gaps meeting at a right angle need at least 548 ticks under the
projection. The planner took 573 at 100,000 steps.

**Equal progress and speed can hide a lost finish.** On the
[crouched crossing](evaluation/challenges/jumps/ceiling/crouched-crossing.course),
run once, jump, then press sneak on landing. The landing move would
leave the stone. Sneak clips it at the edge without clipping speed.
Jump at once. The head now hits on the second move, the player stays
crouched through move five and lands on move six. The whole crossing
takes ten ticks, matching the conditional lower bound. Through tick ten
the projection also admits jumping first, running once and then
crouch-jumping. Requiring the held move to end over the start stone
leaves only the run-first timing.

[Reflect the first four inputs](evaluation/bound/test_folded.py)
about the forward axis. On tick four both players have exactly the
same x and x velocity bits. Relative to spawn the good player is at
z = 0.10654 with sideways speed 0.02355. The other has both signs
reversed. Even giving the second player the full speed along x, the
only remaining timing that could finish by ten is a six-tick jump.
In free horizontal flight project onto (0.90, 0.43), of length less
than one. The second player's projected speed is below 0.191600.
Even aiming every push perfectly, the first five moves cover at most
1.358129 along that direction. The nearest edge of the required
footprint is over 1.420 away in projection. This exclusion assumes
the same push and drag allowances and no edge holds during those
five moves. Both replays use the same last six inputs.

**Spend the two numbers on timing.** The
[planner](engine/src/search/approach/shadow/rhythm.rt) smooths a
line through the inner half of the footprints. It tries running and
jumping along that line, then fits headings using the original
two-dimensional squares. A three-block center spacing needs 1.52
between the inset edges used for these timings. A short jump at
steady speed covers only 1.465. The planner arranges a crouched
jump instead, allowing for the weaker pushes and asking for the
launch footprint as well. Giving up position for free can overstate
speed there. Reserving some speed and distance for steering made long
chains much more reliable.

At a right angle the neighbors of the corner can be close enough to
skip the corner itself. First try short jumps across the diagonal,
starting the fit with the launch aimed outside the turn and the air
pushes back inside. Choosing the sign by alternating alone lost one
of the two families below. If this fails, restore the corners. Simply
charging the shorter chord often scheduled the next support too soon.
All of these choices are guesses. Only a replay counts.

Both planners had 100,000 steps per course. Each layout has 128 gaps
between level stones under a continuous roof at y = 3. The earlier
planner is 588e838.

| Layout | Earlier finishes | New finishes |
|---|---:|---:|
| Regular zigzags, spacing 2, seeds 0–67 | 68/68 | 68/68 |
| Spacing chosen from 1, 2, 2, seeds 7000–7031 | 26/32 | 32/32 |
| Unequal gaps, seeds 0–19 and 8800–8831 | 0/52 | 52/52 |
| Unequal gaps, fresh seeds 30000–30127 | 0/128 | 126/128 |
| Right-angle turns | 6/10 | 10/10 |

Use [irregular](evaluation/bound/test_folded.py) for unequal gaps.
The regular zigzags use [chain](evaluation/bound/test_sequences.py).
Their mean first finish fell from 579 to 564.03 ticks. On right-angle
courses walk two blocks per gap, changing direction every 4, 8, 16,
32 or 64 gaps. Repeat east, south, east, north or east, south, west,
south. With turns every eight gaps both took 510 ticks. The two
unresolved fresh seeds were 30046 and 30060. Both begin with a wide
crossing followed by another turn. A failed fit leaves the timing open.

Minecraft 26.4.1 matched 265,535 ticks of 508 winning replays including
all eight orientations of the opening, plus the ten-tick mirrored miss.
The [unequal gaps](evaluation/challenges/jumps/ceiling/unequal.course)
took 88 ticks on the first route and 78 after refinement.

### Carry the direction out of the opening

On seed 30060 the first stones are at (3, −1) and (4, −2). Relative
to spawn the player leaves the ten-tick opening at (2.440, −0.266)
with velocity (0.212, −0.021). Two moves into a standing jump the
coasting position is (2.767, −0.299). The next footprint is a block
away from there. Even aiming both pushes perfectly in free flight
adds only 0.5322 before landing. The scalar guide was counting speed
in a direction the player had yet to turn.

For the first two short gaps after the opening, measure from the
coasting position to the square. Extend the guide if the distance
plus the credited coast exceeds the scheduled travel. The two and
six moves used to estimate the coast are guesses. Stop at another
wide gap because an edge hold can change position without changing
speed. Seeds 30046 and 30060 now take 650 and 695 ticks. On fresh
[irregular rows](evaluation/bound/test_folded.py) with 128 gaps
(seeds 50000–50255), finishes rose from 247 to 253 of 256.

### One roof separates takeoff from landing

A standing jump from stone hits a continuous roof two blocks above
the feet on move one, or three blocks above on move five. Either
collision leaves the same height and vertical speed. Falling back
to the high stone takes two more moves, to the low one six. So for
two floor heights a block apart, a standing jump that hits the roof
and lands without intervening contacts costs

    3 + 4 [start low] + 4 [end low] ticks.

Climbs and drops both take seven moves. In a chain of such jumps,
each intermediate high contact contributes three ticks and each low
one eleven, independent of the neighboring heights. This only prices
a chosen sequence. Horizontal reach and collision can still prevent it.

The [planner](engine/src/search/approach/shadow/levels.rt) picks a
sequence in one pass over the sorted stones. On a climb, stay short
of the high face through move two. On a drop, clear the old stone
by then or the player lands back on it. Fit these limits and the
landing squares together. Skip a low contact when a single long jump
can replace two. On close alternating stones, running off the high
edge and falling takes six moves including the run. Trying this on
every drop lost too much speed on bends. Alternating with jumping
kept all 24 development finishes at spacing two and cut their mean
first route from 898.5 to 867 ticks.

Both versions had 100,000 steps. The [generator](evaluation/bound/test_folded.py)
uses both starting heights, four height patterns and three spacing
rules (two, three or a random choice of the two). For each row add
−1, 0 or 1 sideways at every gap. Development seeds were 0–11,
fresh seeds 100–111. On fresh rows and the fresh flat sample above,
the three low seed bits negate x, negate z and swap axes in that order.

| Two heights | 5b006c1 | With the new schedule |
|---|---:|---:|
| 16 gaps, development | 199/288 | 288/288 |
| 128 gaps, development | 52/288 | 288/288 |
| 128 gaps, fresh | 37/288 | 288/288 |

On the 37 shared fresh finishes, mean work to the first route fell
from 56,273 to 14,706 steps. Final routes averaged 967.1 ticks against
959.5 before. Fifteen were faster, four tied and eighteen were slower.
The schedule favors finding a way through. It gives no optimality bound.

Minecraft 26.4.1 matched 1,084,265 ticks on 1,561 routes. These include
the first finishes above, the [new challenge](evaluation/challenges/jumps/ceiling/two-levels.course)
and the successful flat rows from seeds 15000–15063, 30000–30127
and 40000–40255.

### Choosing where to hit a changing roof

For a standing jump from stone, a roof three blocks above takeoff
can stop the rise only on move five. In free flight the feet are
1.166, 1.249, 1.252 and 1.177 blocks up after moves four through
seven. The head has 1.2 blocks of room. Minecraft resolves height
before moving sideways, so **the footprint after move four decides
the hit**. To pass through an opening, keep the footprint inside it
on moves four, five and six. Otherwise the player may hit the side
of a block even after missing its underside.

The [planner](engine/src/search/approach/shadow/levels/roof.rt) tries
one sequence of hits and misses along a row. Each becomes an interval
on the same positions used to fit the landings. Intersect the opening
with the space between any lower lips. On the forward pass, apply
Minecraft's horizontal speed cutoff even when the steering calculation
treats velocity as continuous. Omitting either detail cost a finish
in the diagnostic sample. The intervals sample a single line of blocks
over each gap. Only replay checks the whole footprint.

A lower roof can also make it worth **crouching on the way down**.
On [this drop](evaluation/challenges/jumps/ceiling/duck-on-descent.course),
remove just the sneak key on tick eight. Position and velocity still
match at the end of that tick. The feet are 0.7358, 0.4315 and
0.0549 above the landing on ticks eight through ten. Under a two-block
roof, a crouching player fits on tick nine and a standing player has
to wait until tick ten. The crouching player enters on tick nine and
keeps 0.1342 forward speed. The standing player clips the edge at
x = 1.7 and loses all forward speed. Both land on tick eleven.
Only the early crouch reaches the goal on tick 21.

The [generator](evaluation/bound/test_roofs.py) combines nine roof
patterns with level ground, two heights, a random walk or flights
of eight stairs up and down. From rest, advance two or three blocks
along the row and at most one sideways per gap. Use seeds 0–7 for
development, 100–107 for diagnosis and 200–207 for a fresh test.
In the latter two sets use the three low seed bits to negate x,
negate z and swap axes in that order. Each search had 100,000 steps.

| Changing roof | 78748ae | With local timing |
|---|---:|---:|
| 16 gaps, development | 205/288 | 288/288 |
| 128 gaps, development | 48/288 | 288/288 |
| 128 gaps, diagnosis | 49/288 | 288/288 |
| 128 gaps, fresh | 50/288 | 288/288 |

On the fresh set the 238 new finishes took a median 17,729 steps.
Of the 50 shared finishes, 48 tied. On two rows with two floor
heights the new routes took 390 and 426 extra ticks (gap seed 205
and vary seed 201). A single schedule can take unnecessary jumps.
Letting the jump search try shortcuts even when the roof makes
the stand count high helped on the 205 shared short rows. Final
routes averaged 148.65 ticks, down from 156.23 without that search
but still above the earlier planner's 146.97.

Minecraft 26.4.1 matched 1,521,926 ticks on 1,473 winning routes.
These were the first finishes above, 320 older flat and two-height
cases and the new drop. It also matched all 21 ticks of the miss.

### Which landings can a long jump skip?

Two five-block jumps can each work in isolation yet fail together.
The first may need to land near the back of the shared stone and
the second to leave from the front. A useful price for a jump is how
much of that stone it uses up. Take the full forward distance in
free motion between launches, including the landing tick, and
subtract it from the distance between centers. A positive difference
must come from starting ahead of center or landing behind it, or both.

The [shortcut search](engine/src/search/approach/shadow/levels/skips.rt)
guesses an incoming speed of 0.32 and a saving of twelve ticks per
skipped landing, less four ticks per block of shortfall. Work backwards,
comparing the next ordinary jump with a skip plus the best remaining
savings. Leave one ordinary jump to recover unless the shortfall is
under 0.35 and the next pair spans only four blocks. This takes linear
time for the chosen prices. Neither the speed nor the spacing rule
is a bound on the player.

Fit the selected jumps together, trying fewer run-up moves and
running off close drops. On a drop past an intermediate stone,
the old footprint must already have cleared that stone when the
feet cross its top. Use the same vertical arc as for landing there.
Restore the original timing near large misses and fit again, widening
the repair to neighbors on a second failure. Keep only simulated
finishes. A tight horizon can still use the shorter schedule even
if the original route never fit.

On [two skips](evaluation/challenges/jumps/ceiling/skip-two.course)
a 78-tick horizon rules out the 105-tick schedule. The planner skips
the stones at x = 5 and x = 12 and finishes at step 1,075. At four
million steps it reaches 77 ticks. The previous planner found no route
at that horizon even with the larger budget.

Compare with 6fe444f at 100,000 steps using the changing-roof
generator above. Seeds 300–307 use the same transformations as
200–207 and were set aside until the changes were finished.
All 1,440 first finishes kept their tick and work counts.

| Gaps and seeds | Faster | Tied | Slower | Total ticks before | After |
|---|---:|---:|---:|---:|---:|
| 16, 0–7 | 154 | 126 | 8 | 44,138 | 41,769 |
| 128, 0–7 | 225 | 63 | 0 | 397,292 | 354,054 |
| 128, 100–107 | 220 | 68 | 0 | 397,188 | 353,772 |
| 128, 200–207 | 216 | 72 | 0 | 397,258 | 356,573 |
| 128, 300–307 | 220 | 68 | 0 | 397,017 | 352,505 |

On gap seed 205 the fit took 1,524 ticks down to 1,171. Splitting
the remaining work among three searches missed a further shortcut.
After a successful refit, when fewer than 90 steps per tick remain
for guessing, give one greedy search the whole share. It got to
1,124 ticks at step 96,141. On vary seed 201 the fit alone took
1,521 down to 1,084. Both beat the earlier times under the same
budget. Spending more time can change which approach wins. At four
million steps the planners tied at 1,105 on gap, but vary went from
1,063 to 1,079. An early improvement can displace a route that is
easier to shorten later. On short rows the worst loss was 42 ticks.
Using a single greedy search more broadly raised the number of short
regressions from eight to 28.

Minecraft 26.4.1 matched 1,458,828 ticks on the final routes from
the table and the 77- and 78-tick routes on the new challenge.

### How much speed can a landing preserve?

On one axis, the fastest arrival depends on **where** the player
lands. Consider free motion with prescribed positive drag k and any
push in [−r,r] each tick. At each old position x let the reachable
speeds be [G(x),F(x)]. The next position y is possible exactly when

    x + G(x) − r ≤ y ≤ x + F(x) + r.

The new speed is k(y − x). So take the leftmost feasible x for
maximum speed and the rightmost for minimum speed. Starting from a
point, both bounding curves stay increasing and piecewise linear.
On the upper curve map each vertex (x,v) to (x + v + r, k(v + r)).
At the left edge, decreasing the push traces the remaining straight
segment. Reflect both axes for the lower curve. Clip both to the next
position window. Convexity survives the linear update, projection and
clip, so all speeds between the curves remain possible.

The [planner](engine/src/search/approach/shadow/levels/speed.rt)
tries up to four extra running ticks where this calculation runs out
of room. It reserves 3.5% of the push for turning and can restart with
a guessed speed range after restoring an ordinary jump. Only the
one-axis calculation for fixed gates is exact in real arithmetic.
The other axis shares the push, speed can reset, and the player can
hit a wall. Only replay accepts the result.

On [land and drop](evaluation/challenges/jumps/ceiling/land-and-drop.course)
the 64-tick route catches the stone at x = 14 from x = 15.068 on
tick 51. It lands at x = 15.346, already off the stone, and falls on
tick 53. Change only tick 52 to `war105` and the player lands at
x = 15.2995. That overlap of 0.00049 blocks keeps the feet
at height 3 for another tick. With a 64-tick horizon and 100,000 steps,
ccd8dbd found no route. The new planner takes 1,391 steps to find
64 ticks and reaches 62 at step 61,524. Both find 60 with four
million steps and the default horizon.

In a separate rational arithmetic check, 14,400 curve updates agreed
with taking the convex hull of all vertices pushed to both extremes,
then clipping it. Keeping independent position and speed intervals
instead lost 7,884 ticks on the 288 long development rows in a paired
prototype comparison. Reusing the previous steering angles after a
schedule change also hurt. The new run-ups change the entry speeds.

Compare with ccd8dbd at 100,000 steps on the changing-roof generator.
Seeds 400–407 use the same transformations as 200–207 and were set
aside until the changes were finished. All 1,440 first finishes kept
their tick and work counts.

| Gaps and seeds | Faster | Tied | Slower | Total ticks before | After |
|---|---:|---:|---:|---:|---:|
| 16, 0–7 | 168 | 93 | 27 | 41,769 | 39,628 |
| 128, 0–7 | 224 | 56 | 8 | 354,054 | 327,245 |
| 128, 200–207 | 227 | 56 | 5 | 356,573 | 325,942 |
| 16, 400–407 | 166 | 110 | 12 | 42,920 | 40,693 |
| 128, 400–407 | 226 | 58 | 4 | 355,617 | 327,964 |

Gap seed 7 on the short wave fell from 179 ticks to 136. At four
million steps the long two-height rows tied at 1,105 on gap seed 205
and improved from 1,079 to 1,051 on vary seed 201. Three losses
exceeded 30 ticks at the smaller budget. Each time the whole fit
failed and the first route stood. The largest was 221 ticks on vary
seed 404 with a wave floor. The last fit missed a single constraint
by 0.056 blocks against a tolerance of 0.0398.

Minecraft Java 26.4.1 matched 1,064,095 ticks on 1,448 winning routes
including all 1,440 final routes above. It also matched the 64 ticks
of the altered landing.

### Can a missed landing rejoin its route?

On wave floor, vary roof, seed 404, the missed face is **the lip
of the roof**. The free fit puts the player at z = 99.7162 on tick
369. The physical limit is 99.7, with a further 0.04 reserved for
steering. Replay clips the move and loses all forward speed. Six
moves later the schedule calls for running past 101.3 to leave the
next stone. Simply moving the approach back would miss that edge
instead.

After the last shortcut schedule fails, [fit](engine/src/search/approach/shadow/levels.rt)
up to 32 moves before a miss and 32 starting there. Freeze the
earlier moves, aim 0.005 inside the faces and penalize changes in
both final place and speed. For a free suffix with the same pushes
and drags, the error in place after j more ticks is

    e + (1 + k₁ + k₁k₂ + … + k₁⋯kⱼ₋₁) f

for joining errors e in place and f in speed. The coefficient stays
below 11.112 on stone. Fit until both errors are below 0.000001
per axis or give up after 16 passes. Keep the original reference
outside the window. Replay the whole route with the usual steering
corrections. A speed cutoff, wall or changed contact can invalidate
the calculation.

Four passes on moves 337–400 gave 1,205 ticks at step 85,962, down
from 1,550. An offline experiment froze the inputs themselves. Round
the failed fit's headings to the nearest table entry from move 337
onward. Fit turns that preserve the predicted final place under
the same drags, dropping small turns and fitting again. Changing
just **eight angles between ticks 340 and 364** cleared the lip at
99.69948 and ran off at 101.30564. All 841 remaining inputs stayed
the same. Another fit changed seven angles and left the stone
sideways at x = 2.313 on tick 374, falling a tick sooner. Both
finished in 1,205.
The [test](evaluation/bound/test_rejoin.py) replays the 64 moves
where the two repairs differ from the miss.

**When can four turns rejoin exactly?** Fix four pushes in a free
stretch with no resets or rounding. Use their actual lengths and
allow continuous headings. Let B have one column per push u, its
contribution (a u, b u) to the endpoint in place and speed. Rotate
each u a quarter turn to form A. For s the four sines of small turns,
their exact effect is A s − B h(s), with h(t) = 1 − √(1 − t²) applied
componentwise. To add y to the endpoint, iterate

    s ← A⁻¹ y + A⁻¹ B h(s).

Suppose A is invertible. In maximum norm take 0 < r ≤ 1/2 with
‖A⁻¹ y‖ ≤ r/2 and 2r ‖A⁻¹ B‖ < 1, using the maximum absolute row
sum for matrices. On that box h is at most r² with derivative at
most 2r in magnitude. The iteration stays in the box and contracts,
so it converges to an exact rejoin. Check intermediate clearances
separately. Parallel pushes can make A singular.

On the last four moves of the local fit the [rational check](evaluation/bound/test_rejoin.py)
takes the stored binary64 vectors and the pre-repair endpoint as
exact data. It gives r = 0.000008 and ‖A⁻¹ B‖ < 37. This is an
existence test for the free model. The planner uses the approximate
join and real keys.

Compare f52d385 at 100,000 steps on the 1,440 changing-roof rows
above, plus 16 and 128 gaps with fresh seeds 500–507 and the same
transformations. All 2,016 first routes and their step counts stayed
the same. Three final routes improved, all at 128 gaps. Besides 404,
the two-height cave went from 1,451 to 1,163 on seed 400 and from
1,423 to 1,158 on seed 500. Every other final route kept its inputs.
Minecraft Java 26.4.1 matched the three new finishes, the miss and
both sparse repairs.

On 288 more rows with 128 gaps and seeds 600–607, both planners
finished every course with the same first and final inputs and the
same step counts at those finishes. Changing the budget can change
the schedule. On the two-height cave with seed 400, a 60,000-step
budget gave the old planner no finish and the new one 1,163 ticks
at step 53,457. On the walk floor with cave seed 3, both planners
found 1,197 ticks at step 75,982 with a 90,000-step budget, yet both
stayed at 1,442 ticks with 100,000 steps. Minecraft matched both
shorter-budget routes.

What mattered? Allowing 96 ordinary sweeps instead of 24 under the
same budget missed all three improvements. Applying the lighter
turn penalty and smaller inset to the whole line in the last attempt
found all three, at an extra 2,188–4,564 steps over local repair.
Removing the endpoint penalty from local repair also found all three.
On 404 it left a position error of 0.00538 in x at tick 400, against
less than 0.00000002 with the penalty. Even the larger error let the
route finish. On cave 400 the window reached the goal, so there was
no suffix to rejoin.

### Choosing a schedule by what can finish it

On an open row with stones at 0, 2 and 5, allowing four running
moves before each jump gives 24 ticks in the one-axis model. Allow
any number and the [backward search](evaluation/bound/schedules.py)
takes five runs and one jump, finishing in 17. A straight sprint
already passes the edge on move four. Turn the **first** move instead.
In replay the displacement at four falls from 0.83161 to 0.75520.
The fifth move stays grounded all the way to 1.02426, leaving enough
speed to skip the middle stone. Turn farther and the jump falls short.

Use free horizontal motion with signed pushes in [−r,r]. Use (drag, r)
of (.546, .13) for runs, (.546, .3274) on launch and (.91, .026) in
the air. Start at rest. Visit an increasing subsequence of integer
positions at least two apart, at heights 0 and 1. Jump in 9, 12 or
14 moves or run off to a lower stone and fall in five. Require a
footprint within .76 of center one move before touchdown and also
on the goal tick. The departure move, either touchdown or the last
run, may leave the stone and must clear .84 for a fall. Stay over the
stone until then. Keep .84 clear of a higher face after move two on
the way up and of a skipped higher stone just before crossing its
top on the way down. Ignore sideways movement, rounding, resets,
sneak, collisions and other timings.

**Price the ending.** Just before landing on each stone, store the time
a particular ending takes and the convex polygon of (position, speed)
that can use it. To prepend one move with drag k, clip the ending to
that move's position gate. Each remaining (y,w) allows exactly

    x = y − w/k,       w/k − r ≤ v ≤ w/k + r.

So take both endpoints at each vertex and their convex hull. If an
ending that costs no more accepts the whole polygon, discard the new
ending. Every earlier gate and move preserves inclusion. This compares
different timings without averaging their speeds. Apply the same
test between running moves, separately from pre-landing states. When
testing a prescribed limit on runs, a replacement must also leave
at least as many runs available. No jump price or skip spacing is
needed. Incomparable endings can still be numerous. Containment
alone gives no polynomial bound on how many survive.

**Sixteen supported runs erase the approach.** Take the box of
positions within .76 and speeds within .33 of zero. This speed cap
holds before touchdown and survives the landing and all ground runs.
For at least one supported run require also |x + v| ≤ .76 + .13
relative to center. This cuts the starting box to a hexagon D.
Let E be the image of the box after 16 runs, clipping to the stone
after each. The [rational check](evaluation/bound/test_schedules.py)
reaches all 16 vertices of E from each of the six vertices of D.
Convexity of the whole trajectory therefore gives the product D × E.
A longer run starts in D and its last 16 steps still start in the
box, so it can be replaced by 16 with the same endpoints. Allow one
further move off the edge. From (.56,.33) the maximum speed at .76
on move 15 is below .1523. Move 16 attains over .1531 there, a state
unreachable on any earlier move.

**Two interchangeable skips.** Place level stones at offsets 2, 4,
6 and 10. Repeat 65 times. From rest, jumps of 2, 4 and 4 blocks
can end at the last center with speed .25 after touchdown. From
that state both 2, 4, 4 and 4, 2, 4 reproduce it ten blocks along.
These are rational polygon checks. On this level row .30 bounds speed
before touchdown and after a run. Even using the last overhang move,
the next eleven moves and both footprint allowances, the span is
below 5.888 blocks. So every route must touch both 6 and 10 in
each section and take at least two jumps to reach 6. At least
2⁶⁴ different schedules attain the minimum of 2,340 ticks in the model.

The floating-point search kept 1,881 endings across the 261 stones,
at most 11 per stone. On the two-height rows from [the roof
generator](evaluation/bound/test_roofs.py), seeds 200–207, 128 gaps,
discarding roofs and the sideways coordinate, it kept 3,419 to 6,570,
up to 187 per stone. These are retained pre-landing labels, excluding
temporary run-ups. Each returned schedule passed a forward polygon
check. With zero to two runs, all 64 three-gap rows with spacings
2 or 3 and heights 0 or 1 agreed with exhaustive forward enumeration.
Run `python evaluation/bound/test_schedules.py` for the long rows.
Floating comparisons allow 10⁻¹². The planner is unchanged.

**Where the projection fails.** At (0,0), (2,1), (4,0), keeping only
the earliest arrival at the rise takes 17 ticks. A run before the
first jump delays the landing but lets one further run start the drop
in time for 16. Minecraft also admits 15 by passing to the side of
the rise. The schedule calculation gives no Minecraft lower bound.
Minecraft 26.4.1 matched both routes, the three first-yaw variants
above and 16 mixtures of the interchangeable skips, 37,440 ticks on
the long routes. Each mixture uses the same three sets of headings
fitted separately for the opening and the two repeating sections.

On that same row the live planner at four million steps reached
1,995 ticks. Between ticks 48 and 54 it ran from the stone at 14
to the one at 16, staying grounded. The [step retry](engine/src/collide.rt)
can carry a runner across a gap. The schedule model has no such edge.
The [contact windows](evaluation/bound/windows.py) give 1,950 as a
conditional lower bound, leaving 45 ticks open.

### How many endings must we remember to prove a time?

On the [one-axis schedule problem](#choosing-a-schedule-by-what-can-finish-it)
we can throw away **all suffix identities** when working backwards.
The [deadline solver](evaluation/bound/deadlines.py) stores sets of
arrivals that might finish in time. They may include fictitious arrivals.
It keeps just one actual schedule under consideration on the forward
walk. When that walk fails, it learns a geometric exclusion and tries
again. This is a form of abstraction refinement. The useful distinction
here is between remembering every possible witness and preserving
one particular failure.

**A linear first pass.** Give each stone two nodes, just before landing
and just before a run. A flight edge includes the last move before
departure if there is one. That move can pass the edge. A separate
edge stays on the stone to allow another run. From spawn the switch
to running takes no time. From a running node the stay costs one tick.

For each node and deadline t, cover every state that could finish
within t. Pull each successor's cover for t minus the edge time through
the entire edge, clipping to the position and speed box. Take the hull
of these answers and the previous cover. Round **outwards** by taking
the hull of the corners of the lattice cells containing the vertices,
leaving coordinates already on the lattice alone. Store changes only.
At a running node feed each change back through the one-tick loop.
Inclusion follows by induction on time, ordering the zero-time edge
after its destination. Only the goal starts with a free finish.

The covers are nested. Every strict change adds at least one previously
uncovered lattice point in the box. With a fixed mesh, bounded box,
bounded degree and bounded flight duration, the number of changes and
the work per node are bounded independently of row length. The queue
jumps directly to the next event. This counts arithmetic operations.
The bound for the chosen .00001 mesh is huge. The implementation works
on polygon vertices and never enumerates the lattice.

**An exact answer despite rounding.** Start with the first deadline
whose cover contains spawn. For a single prefix compute the exact
polygon P of arrivals by the forward rule. Try each outgoing edge
unless its image misses the successor cover at the remaining deadline.
At the goal the prefix itself gives a feasible schedule. If every
choice fails, each child has a cover disjoint from its image of P.
Pull those covers back separately. Their union contains every possible
finish and misses P. Join pieces by convex hull or round outwards
only while they still miss P. Save the result for any later query at
this node and deadline. When another query replaces it, a parent can
still use the old cover that excluded its own arrivals.

There are finitely many prefixes at each deadline. A failed attempt
at spawn rules out that time. By the sixteen-run result, 17 runs
and a flight of at most 14 ticks per gap suffice if anything works.
The first successful deadline is therefore optimal. On (0,0), (2,1),
(4,0) the table promises only a lower bound of 15. The forward walk
rules out 15 and finds 16 with a run before the first jump and one
before the fall. The 15-tick sideways route in Minecraft still stands.

**Why one correction can stay small.** Let the rejected P have m
vertices. Even if the union of compatible endings has arbitrarily many
components, there is a cover missing P with at most m + 4 pieces.
The pieces being combined are compact and disjoint from P. Add a
small closed square to P, halving its side until they all still miss
the enlarged polygon. Its edge directions come from P and the square.
For each edge keep the part of the bounding box of the endings on
the outside of that edge. Each part has at most five vertices, misses
P and together they cover every ending. This works for a point or
segment too. The solver uses this construction when the tighter merges
would exceed m + 4 pieces or 16(m + 4) total vertices.

Each forward move transforms the polygon linearly, adds a line segment
and clips to two parallel half-planes. These operations add at most
four vertices per tick. Thus an n-gap row needs at most O(n³) stored
polygon vertices across O(n²) possible node and deadline pairs,
including the covers retained on the active stack. This does **not**
bound the number of replacements or the bit lengths of the rationals.
The forward walk can still take exponential time.

**The geometric part extends to higher dimensions.** For a full
dimensional polytope P with f facets, dilate slightly about an interior
point instead. The same argument takes f convex pieces. This is sharp
for arbitrary compact sets of endings. Put a point just outside the
relative interior of each facet. Every pair's midpoint is inside P
if the displacements are small enough, so no convex piece avoiding P
can contain two. For a single rejected point in d dimensions, use a
small simplex around it. The resulting d + 1 bound is also sharp.
Cover a sphere around the point by closed convex pieces avoiding it.
Each piece lies strictly on one side of a plane through the point.
With at most d normals there is a nonzero direction with all dot
products nonpositive, by a null vector or by solving for all −1.
That direction on the sphere is missed. In four horizontal state
coordinates this gives five pieces for **one** rejected state. It
does not preserve all previous failures or solve the problem of
computing exact preimages through Minecraft collisions.

**Measurements.** Run `python evaluation/bound/test_deadlines.py`
with gmpy2 for faster exact arithmetic. Every schedule also goes
through the forward polygon calculation from spawn. The solver agreed
with the earlier exact solver on all 64 three-gap rows with gaps 2
or 3 and heights 0 or 1. On the 261-stone row with at least 2⁶⁴
fastest schedules it proved 2,340 ticks. The initial table had 2,600
changes and the walk visited 196 nodes without backtracking. On
the eight 128-gap rows above it recovered all eight times. Five
initial bounds were already tight. The largest gap was two ticks.

For longer rows extend seed 202. Count all node visits over every
deadline tried, including repeated visits. The last column counts
pieces in the largest single correction.

| Gaps | Initial bound | Optimum | Table changes | Visits | Most pieces |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 128 | 971 | 973 | 2,386 | 497 | 4 |
| 256 | 1,933 | 1,936 | 4,494 | 1,132 | 5 |
| 512 | 3,843 | 3,849 | 8,951 | 4,780 | 5 |
| 1,024 | 7,685 | 7,691 | 17,925 | 5,210 | 5 |

The last row spans 2,574 blocks. At most 18 changes occurred at any
one node. The six failed deadlines made 4,349 of the 5,210 visits.
The repeated failures on the shorter rows explain why a count of
table entries alone is a poor predictor of search time. This is an
offline rational calculation taking minutes on the longest example.
It changes no Minecraft search rules or bounds.

**What about learning the failed moves directly?** A separate floating
point trial found the cheapest schedule avoiding a list of forbidden
strings. At a failed transition, try starting with the whole position
and speed box and work back to the shortest suffix that still fails.
With no such suffix, exclude the prefix from spawn. Match these strings
by relative move and gate geometry anywhere on the row. On seed 202
at 128 gaps this took 263 revisions, accumulating 1,501 exclusions,
some 33 moves long counting a flight with its departure as one move.
It found 973 too. The deadline calculation can share a failure across
different strings whenever they reach the same excluded region.

### The last obstacle can decide the first move

Give every stone in [Row](#choosing-a-schedule-by-what-can-finish-it)
either height 0 or height 1, with centers three blocks apart.
**An exact schedule for any length takes one backwards scan and one
forward walk.** After compilation each gap costs a table lookup and
an integer addition. The decision can still depend on a stone
arbitrarily far ahead.

Write the heights from spawn to goal. The two courses below differ
only on the penultimate stone. Insert n copies of 1010 just after
the first two zeros. Each copy adds 37 ticks to **every** entry.

| Heights before insertion | Jump immediately | Run first |
| --- | ---: | ---: |
| [001010101](evaluation/challenges/jumps/chain/penultimate-low.course) | 81 | **75** |
| [001010111](evaluation/challenges/jumps/chain/penultimate-high.course) | **82** | 83 |

Three runs before launch work on the low version. From rest the
direct jump loses six ticks. Raising the penultimate stone makes
the direct opening win by one. No fixed lookahead can always choose
the optimum, even given the course length and goal. This is about
the projected model. Both winning schedules also work in Minecraft.
The comparison between openings is unproved there.

**How can a bounded table see that far?** The [compiler](evaluation/bound/transducer.py)
reads from the goal towards spawn. Keep the exact polygon and time
of each surviving ending as in the suffix solver. Put each polygon
in coordinates relative to its own stone. Retain the front stone
and every stone close enough to be reached from the next stone that
could be prepended. A flight in Row spans at most six blocks.
Remember heights and whether the goal is among them. Subtract the
least time at the front from *all* retained times, including those
of possible skips. If the front has no labels, subtract zero.
That common offset is paid on the transition.

To prepend a stone, pull the labels through the local landing,
run and flight edges. At each node process them in increasing time.
A cheaper or equal ending whose polygon contains another works
for every approach to it. The sixteen-run product above ensures
that running the loop eventually adds nothing. Each surviving
label stores the target stone, jump or fall, number of runs and
target label index on the transition. When two normalized tables
coincide, every earlier extension has the same choices and costs
up to the offset. The stored links can still lead to completely
different endings. Start from the goal at each allowed height and
enumerate every extension of every new table, including the
separate opening from rest. **Closure is an executable induction
over all course lengths.** There is no rounding or correction walk.

For time alone, normalize each state by the exact cost of one
reference opening. Add the destination's reference cost and
subtract the source's on each transition. Pay the initial state's
reference cost once. These terms telescope. Partition by the other
opening costs and by the pairs of edge cost and destination class,
refining until stable. Any two states split at a finite round have
some prefix distinguishing their relative prices, by induction
on rounds. In one final class every prefix gives identical relative
prices. This is weighted automaton minimization. It forgets the
links needed to reconstruct a schedule.

| Allowed centers and heights | Tables with links | Time states |
| --- | ---: | ---: |
| Spacings 2 or 4, all level | 21 | 2 |
| Spacing 4, either height | 18 | 4 |
| Spacing 3, either height | 1,402 | 184 |

Each row is a separate alphabet. The time scan uses constant working
space beyond the input and a counter. Recovering a schedule saves
one transition per stone and follows the chosen links from spawn.
Costs count word operations with a counter wide enough for the total.
The [test](evaluation/bound/test_transducer.py) checks the two short
courses with the deadline solver, forcing each opening separately.
Prepending 1010 to either seven-stone tail returns to exactly its
own table with offset 37. This proves the formulas even with the
opening fixed, since the earlier two stones see the very same
normalized endings.

**Scale and limits.** Run `python evaluation/bound/test_transducer.py`
with gmpy2. On one run compilation and minimization for spacing
three took 141 seconds. With `Random(202).getrandbits(1)` once per
stone after spawn, a million gaps span three million blocks.
The time scan took 0.235 seconds for 9,371,729 ticks. Recovering
the schedule separately took 1.16 seconds for 822,838 legs,
including 42,789 falls and 132,250 total running steps. This
excludes generating the row and fitting inputs. We checked the
chain of legs and its total duration. We did not simulate those
nine million ticks.

Closure need not be cheap or even happen on other alphabets.
For example, a preliminary enumeration with spacings 3 or 4 and
both heights had already seen over 1,200 tables after expanding
just 500, with no closure yet. This says nothing about impossibility.
A different trial rounded every position to a mesh of step h.
The push is a second difference with coefficients 1, −(1+k), k
for preceding drag k, so adding 1.91h to each radius suffices
to cover every original route with lattice-aligned gates. At the
original radii any grid route is real in Row. Even at h = 1/5000
the two times on 32 gaps of seed 202 from the roof generator
were 249 and 250. Exact compilation avoids that uncertainty
where it closes.

**Getting actual inputs.** At four million steps the live planner
took 81 and 82 ticks on the short pair without records. Fit the
chosen schedules with the [heading solver](evaluation/bound/contact_fit.py)
and both 75 and 82 work. On the 32-gap rows of seeds 0–63
the same whole-course fit gave all 64 times. With seeds 0–3 at
128 gaps it found three, and at 256 gaps none, trying margins
.005, .001 and .0001. The fit starts straight with alternating
perturbations, using the scheduled gates and .76 of sideways room
at each two-sided gate.

Instead [fit 160 ticks and keep 80](evaluation/bound/row_keys.py).
The actual position and velocity from replay translate the next
gates by the coasting displacement. This leaves the heading
derivatives unchanged. Replay also carries the flags and memory.
Require the intended ground timing through the overlap. Use a .012
margin. The full schedule still comes from the backwards scan.
Only the heading fit is local. There is no guarantee it will work.

Minecraft 26.4.1 matched **87 routes, 130,241 ticks** with this
method. These were both versions with 0, 1 and 3 insertions, all
64 short random rows, seeds 0–3 at 128, 256, 512 and 1,024 gaps,
and seed 0 at 4,096 gaps. The longest took 38,280 ticks over
12,288 blocks. Give the test script a fresh directory argument
to write the random replays with SciPy and `//evaluation/plan`.
For long traces we passed the route by file to avoid the shell
argument limit, replaying Stride in chunks of 2,048 with the full
state and memory. Minecraft ran continuously. These are legal
witnesses. Neither the fitted times nor the 184 states are bounds
for unrestricted Minecraft. The live planner is unchanged.

### Three other ways to avoid enumerating arrivals

- **Exclude a whole family of bad approaches.** In the
  [two-axis flight model](evaluation/bound/FRAGMENTS.md), a failed
  steering inequality with zero initial velocity price rules out
  a piece of a route even after translation or a different approach.
  Seven exclusions leave just one of 2¹⁶⁹ schedules on a fork course.
  With ε extra push strength, O(1/ε) consecutive flights suffice
  to expose any failure beyond that allowance, even with continuous
  landing windows. The number of possible strings can still be
  exponential in that length.
- **Pull a fixed motion back through walls.** In the
  [rational sweep](evaluation/bound/pullback.py), both surviving
  velocities share a drag coefficient. Deciding which axis moves
  first tests only the sum or difference of incoming speeds. A
  wall overwrites position even on an impact too small to erase
  speed. A prescribed tape of T ticks through full cubes needs
  O(T⁶) incoming regions under the stated bounds, O(T²) with fixed
  incoming speeds. On the [corner](evaluation/bound/test_pullback.py)
  all 17 sampled approaches missed at launch yaw −141.8°. The
  surviving region suggested changing the sixth yaw. At −84.74°
  the approach wins, at −84.75° it misses. Minecraft 26.4.1
  matched all 240 traces over 4,560 ticks.
- **Search the controls in order.** On [two cubes](evaluation/bound/STAIRCASE.md)
  at least 11,801 convex pieces are necessary to represent the
  one-tick winners, even restricted to reachable states at a
  single tick. On the same square at rest, fourteen comparisons
  along Z and one along X suffice to choose an optimal ending.
  A large explicit winning set alone tells us little about how
  expensive one decision must be.

### When can we forget the approach?

On a straight [Row](evaluation/bound/schedules.py) of stones at heights
0 or 1, **no fixed finite table of minimum costs suffices** for gaps
3, 4 and 5 together. The [construction](evaluation/bound/ROW_PHASE.md)
gives N approaches and N continuations for any N. Each pair fits,
but approach i needs one extra tick with continuation j exactly when
i < j. Two diagonal optima through the same table state would let us
exchange endings and avoid that tick. Even a nondeterministic table
reading either way with uniform error below half a tick fails. This
uses arbitrarily precise rational motion. It gives no general runtime
lower bound or corresponding claim for binary64 Minecraft.

One extra four-block level jump at the join removes every penalty in
that construction. We can go further. The following test depends only
on a few nearby stones. **It separates the exact optimum into two
independent problems plus 36 ticks**, whatever the rest of the row.

* Find four interior level stones three blocks apart. Require the two
  nearest gaps on either side, where present, to be at least three.
  Exclude a three-block drop immediately into or out of the group.
* End the left problem just before touchdown on the first stone.
  Start the right problem just before touchdown on the fourth, from
  the outer polygon below. Connect them with three jumps and no runs.

**Why it works.** Speed magnitude just before landing is below .315,
by applying maximum thrust from the .33 launch bound. Touchdown and
running preserve .315. Counting the last departure move, even a level
jump plus both .76 margins falls short of six blocks. A rise is shorter
and a fall without jumping falls short of four. The only possible skip
here is a six-block drop. The guards rule out skipping any of the four
stones, while allowing a skip ending on the first or starting on the
last.

The [check](evaluation/bound/test_seams.py) uses two polygons of position
and speed relative to the fourth stone.

1. For each possible incoming flight, pull the first landing window
   back to just before launch. Intersect with speed ±.33 and position
   ±1.30, allowing the previous move to pass the edge. A fall must
   already have cleared .84. From each vertex propagate the flight
   and three level jumps with no runs. Intersect all the results.
   Every feasible launch can reach **every point of this octagon**.
   The moves and gates are convex for a fixed schedule, so interpolate
   the trajectories for the launch vertices while keeping the endpoint
   fixed.
2. Start with the entire first landing window and speed ±.33. Propagate
   the three jumps, taking a convex hull over 0 through 17 runs before
   each. This outer polygon contains every arrival we need. Sixteen
   supported runs and a final departure can replace any longer run by
   the [run certificate](evaluation/bound/test_schedules.py).
3. For each possible outgoing flight and run count, its image from the
   octagon covers its entire image from the outer polygon. This is the
   important equality. The polygons themselves need not coincide.

Every route gives feasible left and right sections and costs at least
their minima plus 36. Conversely, keep the left optimum up to its
incoming launch. Refit that flight, the three jumps and the outgoing
leg to reproduce the right optimum's next position and speed exactly.
Even if the next move is the final touchdown it can stay unchanged.
Repeat left to right. If two groups share a connecting flight, the
next refit preserves its launch.

**Scale.** The [solver](evaluation/bound/seams.py) caches translated
sections and uses [deadlines](evaluation/bound/deadlines.py) inside
each. With bounded section length this takes linear time and bounded
working space for the time alone, apart from counters and the input.
A section without a split can still be expensive. On the sixteen short
comparison cases, inserting these three jumps gave zero extra runs in
every case with just eight section solves.

Run `python evaluation/bound/test_seams.py` with gmpy2. Seed 202 mixes
gaps 2–4 and both heights with one group per eight gaps. A million
gaps spanned 3,249,687 blocks. From an empty cache 50 section solves
gave the optimal schedule in 13.46 and 14.99 seconds on two runs.
Its 927,195 legs included
36,803 falls and 110,248 running steps for 10,759,315 ticks. We checked
continuity of the legs and the sum separately. This measures scheduling
on a deliberately decomposable family. The million-gap schedule was
not simulated. An earlier generator allowing five-block rises produced
an infeasible section, now a regression case. With a fresh directory
argument the script refits shorter rows using SciPy and Stride.
Minecraft 26.4.1 matched all 24 routes over 35,908 ticks.

### Can branching and actual inputs scale too?

**Branching.** Put level stones every three blocks, in either or both
of two lanes four blocks apart. In the [two-axis jump model](evaluation/bound/LANES.md)
with 12-tick flights, one bit per stone suffices. A lane change needs
a holding jump if it opens the route or immediately follows another
lane change. A joint inequality on both axes forbids those switches
without a hold. Four shared arrival states realize every remaining
word. Even allowing all backward walks cannot improve the optimum.
The [compiler](evaluation/bound/lanes.py) priced one million columns
in 0.033 seconds. Minecraft matched 48 short refits over 18,660 ticks.
The optimum applies to the stated jump model only.

**Actual inputs.** On a different family of isolated stones the
[controller](evaluation/bound/relay.py) handles arbitrary sequences
of 36 jumps, including lateral turns, rises and drops of up to seven
blocks, within its height and length limits. It restores nearly the
same velocity every time. Choose among four sets of headings by the
signs of the two landing errors. Only the next displacement is needed.
This establishes feasibility. The controller does not minimize time.

With SciPy and `//evaluation/plan`, run
`python evaluation/bound/test_relay.py --replay`. Compiling 147 input
sequences including three openings took 1.035 seconds. A million jumps
of seed 4262 produced 10,875,841 inputs in 0.887 seconds. Stride
replayed every tick in 46.22 seconds, carrying the player across
5,264 batches in absolute coordinates to (2355335,104,59). The largest
landing prediction error was below .000000219 blocks. Minecraft 26.4.1
independently matched 14 shorter routes over 37,130 ticks. All these
experiments are offline. The live planner is unchanged.

### When can we act before we know the goal?

A landing can be safe to choose while its steering still depends on
the future. The [online Row solver](evaluation/bound/commitment.py)
discovers both decisions as an irregular course arrives one stone
at a time. Each answer remains optimal for **every feasible extension**
under Row's rules. The solver may withhold all moves until the goal.

**Which legs are safe?** At each stone keep real schedules, each with
its time and its exact polygon of pre-landing positions and velocities.
Discard a schedule only if another reaches its entire polygon no later.
Apply the same rule just before a run. The [sixteen-run result](#choosing-a-schedule-by-what-can-finish-it)
terminates the running loop. On each new stone propagate the arrivals
from every possible previous stone through the local flight gates,
including any skipped stones. For the goal include the final touchdown.

An extension's first unseen landing must come from a stone within four
blocks of the last one seen. The smallest next gap is two and no flight
spans more than six. Keep that whole band, including possible skips.
Every arrival there has a surviving replacement at the same state no
later. If all survivors start with the same legs, commit that prefix.
Any previously optimal continuation still has a way to attain its time.
This works even where no stone was assumed compulsory. It does not
require that every optimum make the same decisions.

**Which pushes are safe?** Let P be the final polygon of the shared
schedule, starting from the already committed state. For each vertex
of P pull its singleton back through the moves. At each earlier tick
intersect all those regions with the forward reachable polygon. Stop
at the latest nonempty intersection. Any one point there can reproduce
every vertex, hence every point of P by convex interpolation. Conversely
a state preserving the entire polygon must be in that intersection.
Choose a point and recover actual signed pushes up to it by working
backwards. The remaining pushes may change. This preserves the induction
when another stone arrives. The test is exact for retaining P. A narrower
set might suffice for the endings that will actually occur.

In any dimension d with convex trajectory constraints and a polytopal
target the same argument works. By Helly's theorem at most d+1 endpoint
requests suffice to explain an empty intersection, including the
reachable set as a common restriction on each request. The number of
vertices to check can still be large.

**A sharp example.** From rest reveal the seven stones
(4,1), (8,0), (11,0), (15,1), (18,0), (22,1), (26,0) before the goal.
Four runs and six jumps through the checkpoint at 22 are safe, totaling
70 moves so far. We can commit the first **42 pushes**. At tick 43,
two requests for the same position 21.24 at tick 70, with speeds about
.0870 and .2914, respectively require positions strictly below and
above 13.331. No fixed 43rd push can preserve both. The
[test](evaluation/bound/test_commitment.py) checks the disjoint intervals
and continues the first 42 pushes to four different optimal endings.
On the [penultimate-stone pair](#the-last-obstacle-can-decide-the-first-move)
the solver correctly waits.

Run `python evaluation/bound/test_commitment.py` with gmpy2. On two
32-gap rows of seed 202, neither with the earlier three-jump split,
the solver committed 222 of 347 pushes before seeing the goal on the
3–4 gap row, and 133 of 249 on the denser 2–3 gap row. The script
replays the pushes against the original rational gates and compares
both optima with deadlines. This is an expensive reference calculation.
The live band contains at most three stones but can contain many
incomparable schedules. Keeping every distinct polygon in a cache
also grew quickly, over 8,000 shapes in just 100 stones in a backwards
trial. There is no uniform delay or table-size guarantee.

### How far does forgetting the approach generalize?

* **Two horizontal axes.** Of 637 integer jumps possible from rest
  at nine timings, [621 form the unique largest set](evaluation/bound/FREEPATHS.md)
  whose members work in any order. This includes rises and drops,
  reversals, branches and cycles. Inside that set one shortest-path
  price per stone suffices. For unrestricted graphs in this horizontal
  model a second search allows every potentially reachable edge.
  Equal prices certify the optimum. The two searches agreed on all 16
  mixed-height examples. Minecraft matched the refitted routes over
  9,088 ticks. The proof omits collision, key and rounding constraints.
* **Exact game inputs.** On an isolated dry stone a [braking and
  centering sequence](evaluation/bound/ANCHOR.md) recovers the complete
  standing start state, down to the position bits, within 99 ticks
  under its support, speed and clearance conditions. Three braking
  headings suffice even at a corner. After settling, reflected triples
  of crouching moves translate by exact numbers of floating-point
  spacings. Sixteen choices on each of 32 jumps give 2¹²⁸ ways to
  approach the same final jump, which begins by backing up. Minecraft
  matched 16 full routes and 32 heading checks over 123,392 ticks.
  The reset buys feasibility at a cost. Faster approaches can carry
  useful momentum through the same stone.
* **A limit and a way around it.** In [dense rational rows](evaluation/bound/DENSE_PHASE.md)
  even when any nonconsecutive subset of interior stones can be skipped,
  a one-pass minimum-cost table can need 2^Ω(√n) distinct states at one
  join. The approach stores information in tiny changes to speed and
  position. The constructed family needs only Θ(√n) bits to price
  arithmetically. At 999,963 gaps one join needs at least 2¹²² states.
  A scan with 138 decimal places certified two times one tick apart in
  about three seconds each. With 24 places it abstained. This concerns
  exact rational motion. It gives no such lower bound for Minecraft.

### When can the planner choose stones before it chooses inputs?

Three results move the horizontal argument closer to the stone tick.
Each has a different scope.

* [Swept clearance](evaluation/bound/CLEARANCE.md) leaves 617 of the
  621 displacements, with a local test for nearby cubes and one bit
  for having landed at rest. On a course made from any sequence of
  the 271 eastward displacements, the other stones are automatically
  clear. A drop of four blocks directly underneath works by curling
  back under the launch stone. A drop of three leaves the head inside
  that stone at the required checkpoint. This proof uses disc pushes.
* [Full sprint](evaluation/bound/CRUISE.md) gives an actual input
  controller for 548 displacements under a sufficient clearance test.
  The next choice is needed only on the touchdown tick. No run-up or
  braking pause is required. After compiling 180,908 short words,
  Stride replayed a million jumps over 10,690,665 ticks. Minecraft
  matched 44 shorter routes covering every displacement and all
  1,936 ordered pairs on level ground.
* [Diamonds](evaluation/bound/DIAMONDS.md) give an optimum even against
  other ways of moving. A local bound on the last attempted move
  controls both how far past the edge the player can be and how fast
  they can leave. On a branching lattice with two rises and a drop
  per module the bound closes with seven column prices. Runs, skips,
  falls and backtracking cannot beat 81 ticks per module under the
  stated stone collision and rounding assumptions. Stride replayed
  100,000 modules over two million blocks. Both long replays stream
  known choices in batches with the full player state carried across.

The [live search](engine/src/search/approach/shadow/free.rt) uses one
time per stone for a proposal on open full cubes. Take the integer
hulls above, leaving out jumps with less than two blocks of separation
on both axes. Project onto distance from the goal along one axis.
Give each possible jump's cost plus the price at its near end to all
cuts it crosses. This lets a jump overshoot any intermediate cut for
free. Prices increase monotonically with distance, and the price
difference across any edge is at most its cost. With these prices,
A* can follow one path through a whole lattice of equally good choices.
Integer time buckets and bounded spatial neighborhoods take expected
O(V + H) work and space for V stones and horizon H with constant-time
world lookups. On maps too sparse for the world grid, checking for
roofs adds O(V log V) time. These costs apply to the proposal. Its
prices cannot rule out a faster game route.

The existing heading fit and tick replay decide whether to publish it.
A diagonal rise can have a second stone extending one of its faces.
Choosing the shared face fixed [a rotated fork](evaluation/challenges/jumps/chain/branching-drops.course).
A full-flight proposal under a roof also consumed time needed by the
short-jump solver, so the index yields to it on finding a low roof.

At 100,000 steps, on [mixed courses](evaluation/bound/test_freepaths.py)
of seeds 0–255, the number reaching the horizontal optimum of 568 ticks
went from 39 to 256. The median cost of a first finish rose from
2,895.5 steps to 4,587. For each i from 0 to 15 concatenate seeds 7i through
7i+6, either straight or facing east, south, west, south, east, south,
west. Finishes went from 0 to 32 out of 32. On the [full lattice](evaluation/bound/test_diamonds.py)
of 9,151 stones the planner found the optimal 4,050 ticks at step
37,252 with only the blocks and goal. Without the projected prices,
every other stone has an earlier arrival. Indexing the stones and
scanning their neighborhoods alone cost 9,151 + 92,667 steps.
Minecraft 26.4.1 matched all 353 routes including 64 axis swaps,
312,646 ticks in total. The live horizon then stopped at 4,096 ticks.

### Can the planner find the long route itself?

Give the [planner](engine/src/search/approach/shadow/free.rt) shuffled
blocks, a start and a goal. It gets no ordering, recorded inputs, target
time or hint about which stones form a fork. Use 21 ticks of horizon
and 128 steps per input block in [these tests](evaluation/bound/test_journeys.py).

A longer trip needs no larger time queue. Every finite cut price is
at most 21 higher than its predecessor. The jump that first reached
the cut started at an earlier one and cost at most 21. Each jump crosses
at most five cuts and consistency keeps the priority from decreasing.
The next entry is therefore between 0 and 5 × 21 + 21 ahead of the
current minimum. Keep 127 buckets and reuse each after draining it.
Fold columns more than five blocks behind the start onto one cut. A distant
outlier can no longer use up the budget for the index.

Fit 128 jumps, committing 120 if more follow. Keep the actual player,
including velocity, and refit the overlap. Even one fixed landing can
be too many. On one line of three-column rises the next footprint
missed by 0.00145 blocks after 128 sweeps. Reopening just the last
jump let the fit move the previous landing. The [short reproducer](evaluation/bound/test_freepaths.py)
needs 2,883 ticks on that schedule. Keep one spare player and the
length of the input prefix to return to. Neither the fit nor its
backup grows with the length of the trip. The world, graph, itinerary
and returned inputs still do.

At a restart, the footprint *before* the last horizontal move may have
landed even when the current one is beyond the rim. On a free landing
undo air drag to estimate that move. After a run use ground drag.
The observed state need not say which came last, so try both. Start
the graph at every plausible support. A tie matters when only one
of two neighboring stones offers an easy next jump. If the first
jump needs a run, aim for the nearest point of the landing after
accounting for incoming velocity. Near a corner, first braking against
that velocity can keep both feet on the platform long enough to turn.

A [four-tick run](evaluation/bound/test_journeys.py) west with
`war135,war,war,war` leaves x = −0.33161 and speed −0.14245. The
footprint has passed the edge of the start block, yet the player can
jump. The strongest ground push of about 0.13 cannot reverse the slide.
A sprint jump east adds about 0.3274. Release the keys for 11 ticks.
The horizontal gain is about 1 + 0.546 × (1 − 0.91¹¹) / 0.09, enough
to return to x = 0.57776. The next jump can start on the same stone.

On a rise followed by another rise the player can clip the next stone
halfway through the first jump. At a reversal on repeated (1,1,±2)
steps, the second stone is directly ahead. Constrain the free moves
along the first chord to stay on the near side of the second stone.
On 256 rises with independent signs from seeds 0–63 the old planner
missed every course at 100,000 steps. The new one reached all 64 in
2,304 ticks. [Inside turn](evaluation/challenges/jumps/chain/inside-turn.course)
is a shorter case where the same correction saves two ticks.

The first pass still favors jumps that compose in the horizontal
model. Allow a run before the opening. If the graph has no path,
try the next larger reach for rises and level jumps throughout.
For example a (3,1,2) rise is too far from rest at the center but
can follow a running approach. These are proposals only. Neither
this extension nor using a shorter flight's hull at a fractional height
extends the proof for the 621 displacements.

For a stress test use [the mixed generator](evaluation/bound/test_freepaths.py)
with three-column rises. Concatenate n = 3 or 7 pieces from seeds ni
through ni+n−1 for 0 ≤ i < 16. Use either a straight line or the first n
of 0, 1, 2, 1, 0, 1, 2 quarter turns. Try both values of `split_flats`,
which inserts skippable stones and stretches the later level jumps.
At 100,000 steps the previous planner reached 64 of 128 goals, 16
within 568n ticks. The revised one reached all 128 within 568n.
The schedule is a target, without a general lower bound. One turning
course took five ticks longer than before. A graph with one arrival
per stone can still throw away a better continuation.

For a moving start, use the 1,200-block setting of the fork, mixed
climb and switchback generators. Sprint diagonally from spawn at each
multiple of 5° and give the planner every grounded prefix of one to
five ticks. It finished all 996, replaying each prefix and new suffix
as one word. These are three layouts with varied starts. They give
no guarantee about an arbitrary state, obstacle or course.

Restart at every landing with more than 4,096 ticks remaining across
all four small fixtures. All 1,640 reached the goal again, 1,594
matching the original finish and 46 improving it by cutting a corner.
The initial proposal can miss those skips when the ordinary graph
already has a path. No optimality follows from a successful replay.

With a requested size of 2,000,000, Stride planned and replayed each
of the following as one uninterrupted route. The largest course files
can now contain 2²¹ blocks. Planning memory still includes the input
and output, even though the fit operates on a fixed number of jumps.

| Layout | Blocks | Ticks | Planner steps |
| --- | ---: | ---: | ---: |
| Full diamond lattice | 2,006,425 | 61,236 | 2,426,764 |
| Repeated forks | 2,000,011 | 10,800,054 | 76,154,270 |
| Climbs and drops | 2,000,009 | 16,755,432 | 135,872,649 |
| Switchbacks | 2,000,017 | 24,000,192 | 165,750,385 |

Only the first time in this table has a matching [diamond bound](evaluation/bound/DIAMONDS.md).
The repeated forks exceed its 100,000-module scope. Minecraft 26.4.1
separately matched 237 smaller replays over 3,409,797 ticks, including
the 128 mixed courses, 64 staircases, 16 stretched openings, four
small and four 100,000-block layouts, and 21 joined routes.

### Can the next jump choose the approach to a fork?

**One landing time is enough to propose a route. One velocity is not.**
Give [north](evaluation/challenges/jumps/chain/crossed-north.course)
and [south](evaluation/challenges/jumps/chain/crossed-south.course)
the same seven cubes. Only the goal flag changes. Rise one block at a
time through (2,0), either (5,±2), then (7,0) at tick 27. The last rise
goes to (9,4s), where s is ±1. Both goals take 36 ticks on this schedule.
At the merge even the *sign* of the required sideways velocity differs.

**Exactly one of 2ⁿ choices.** Drop four blocks to (13,4s) and repeat
with independent signs, translating the coordinates. Fix four nine-tick
rises and an eighteen-tick drop per section. In the horizontal projection
the fork must go to (5,−2s) every time. This holds regardless of how the
previous section ended. The [rational checks](evaluation/bound/test_arrival_forks.py)
use .546 and .91 drag, push discs of radii .32751 and .02611, a speed
cutoff of .003 and footprints just before touchdown. No walls, rounding
or alternate timings enter this result.

Measure sideways toward the exit. At tick 26 the center can be at most
.80001 beyond the merge. If the landing retains velocity v, it moves by
v/.91. Even with full pushes on the following eight moves, v ≤ .099
leaves the footprint short at tick 35. Resetting to zero on the landing
also falls short. For the wrong fork, eliminate the incoming speed
[between footprints](evaluation/bound/bends.py). A displacement d gives
exit speed D d/A + q·u for carry A and drag D. Enlarge every push by
.003 to cover cutoffs. From tick 8 to 17 the player must travel at least
2 − 2×.80001 toward that fork. This bounds how fast they can turn back.
Apply the same calculation from launch to the merge. Even using the whole
landing move and the next eight pushes leaves the center short of 3.19999.
For the opposite fork a rational word returns exactly to rest at the next
center. Translate and reflect it to concatenate any signs. This witness
uses continuous pushes. The planner has to find real inputs separately.

**Choosing a stone without enumerating arrivals.** For equal flight times
let g be the drag product and d each successive horizontal chord. In the
linear equations for passing through centers the demand at a turn is
proportional to d_next − g d. For a path A,B,P,D,E complete the square
in the sum of the three squared demands. The preferred P is

    (B + D)/2 + g ((B − A) − (E − D)) / (2 (1 + g + g²)).

The ordinary midpoint ties the two branches. The correction points to
the opposite branch from the exit. The [planner](engine/src/search/approach/shadow/free.rt)
looks for an actual stone closer to that point at the same height. A pass
costs linear work in the itinerary with constant-time block queries. The
search keeps one graph time per stone, postponing this choice until it
knows the departure. A third graph pass permits longer rises when the
first two cannot connect the goal. Turning these edges on everywhere
lost previously solved climbs.

The center price can still favor the wrong branch. On
[forked approach](evaluation/challenges/jumps/chain/forked-approach.course)
the first and fourth jumps both pull the preferred point toward the
wrong side. If the heading fit fails, try another stone in the direction
of the actual miss and refit the approach and departure together. Neither
price nor miss is a reason to exclude a game route.

**When can a landing be skipped?** At a fixed cadence one jump sends
(p,v) to (p + A v + b, D v + c). The advance of p + A v/(1−D) depends
only on the pushes. On repeated level jumps the steady aligned distance
is [4.32259 blocks](evaluation/bound/test_freepaths.py) in the free
model. A (4,2) jump spends about .14954 more. Fifteen in succession
would need more than the full width of the landing windows from a level
start at rest. For a proposal allow two such skips, counting a full
recovery on a short jump. Giving partial credit for (4,1) repeatedly
made the fit too expensive. The original itinerary remains available
when a shorter fit fails. The allowance is a heuristic, especially
around turns.

**A stronger test in the free model.** Sometimes one arrival can take
over *every* continuation of another through a specified next gate.
The [replacement rule](evaluation/bound/DOMINANCE.md) matches all four
endpoint coordinates by shrinking or reversing push components. The two
extreme costs of the correction come from spending the required movement
as early or as late as possible. On 505 sampled arrivals the rule keeps
101 of 449 candidates for a three-block jump and 21 of 204 for a
four-block jump. Fixed key strengths and collisions can invalidate it.
This rule is not used to discard Minecraft arrivals.

**What changed in play?** Compare with `798dafa` on the same inputs and
step limits. The [fork benchmark](evaluation/bound/arrival_forks.py)
uses 4, 32, 100 or 1,000 sections, seeds 0–7, and either one exit or
both with only one leading onward. At 256 steps per block with a 10,000
minimum, the earlier planner finished none of 64. The new one finished
all 64 in 54 ticks per section. Also try 18 asymmetric forks chosen for
difficulty in all eight orientations at 100,000 steps. Finishes within
72 ticks rose from 116 to 144 of 144. Append 500 level jumps and give
each another 12 ticks. Finishes within 6,072 rose from 72 to 144.

In [crossings](evaluation/bound/test_journeys.py) at size 2,000,000,
seed 303 gives 333,334 forks on 2,000,005 shuffled blocks. Stride
spent 251,157,259 of 256,000,640 steps. One uninterrupted replay reached
the goal at tick 18,000,036 with the predicted branch and velocity sign
at every fork. Minecraft 26.4.1 independently matched 651 smaller routes
over 2,964,186 ticks. The largest run used only Stride.

Both versions finished all 1,376 distinct [level rows](evaluation/bound/skip_rows.py)
at 128 steps per input block. Skips saved ticks on 1,340 and tied on
36, cutting the total from 7,597,848 to 4,893,588. On the 1,217-block
switchback the route cut all 63 corners, taking 13,836 ticks instead of
14,592. A fresh start protects the first two jumps and can miss a skip.
Of 1,577 landing restarts with over 4,096 ticks left on the four earlier
fixtures, 1,410 matched the finish and 167 took longer, all on the
switchback. All 996 moving starts above still finished.

On the expanded challenge set both versions solved 495 of 503 open
courses and 127 of 130 held out. At 100,000 steps the counts stayed
at 404 and 106. The gains here concern specific geometries. Neither
the choice of itinerary nor the time of the first finish is guaranteed
optimal in the game.

### Can every choice of fork be optimal?

Start with level stones at 0, 3 and 6. From 6 onward put a pair
three blocks ahead, one block either side of the center line, and
a single stone back on the line six blocks ahead. Repeat 169 times.
The [generator and check](evaluation/bound/test_forks.py) use one
opening and just two mirrored sets of inputs thereafter. Jump twice
per section. Aim to return to the center line moving at (.22, 0).
The actual endpoints drift slightly.

All **2¹⁶⁹ choices of landing stones** finish in 4,080 ticks in
Stride. The independent [stone bound](engine/BOUNDS.md#waiting-for-a-faster-arrival)
also gives 4,080, conditional on its contact and rounding assumptions.
It reads the blocks alone and allows other timings, paths and inputs.
The live planner found that time at step 170,285 with a four-million
step budget. Its own printed lower bound was only 12.

**Why two corners suffice.** At each return to the center line enclose
all arriving (x, z, vx, vz) in one box. For each choice replay from
the componentwise lower and upper corners, then enclose the four
endpoints together. A corner need never have occurred on a real route.
All jumps start grounded and sprinting after the opening, with the
jump key released on the previous move. No other memory affects these
standing sprints on ordinary stone. Each launch names its own yaw.

For fixed inputs on a free flight, adding a fixed push, adding the
displacement to position and multiplying by positive drag all preserve
componentwise order, including binary64 rounding. The check keeps
vx above .1, excluding the speed reset and suppression of a tiny
move. At each tick the two outgoing vz values have the same sign
and magnitudes above 0.0000005, excluding a tiny sideways snap even
on landing. All cubes end at foot height or below. The feet rise
clear and return on move 12. Before each landing both extreme
footprints lie within .57 per axis of the intended center, so every
intermediate footprint hits that same top. The vertical clip comes
first, leaving no horizontal face in the way. This proves the next
box by induction. Check the final footprint after moving too.

The same check covers all 2⁶⁴ mixtures on the earlier row in Stride,
where they are slower than the best known route. Minecraft 26.4.1
independently matched 16 samples per course (constant sides, both
alternations and 12 random mixtures) and both live planner routes,
108,795 ticks in all. The all-choices argument is for Stride.
Run `python evaluation/bound/test_forks.py` to print the alternating
course and route.

### Pricing a section in two horizontal dimensions

At a landing, two blocks remain to a detour and four straight ahead
to the goal. Measure just before touchdown. With incoming eastward
speed .2, advancing the starting position by half a block cuts the
remaining flight time from 24 ticks to 12. With no speed it still takes
24. The [test](evaluation/bound/test_sections.py) uses a detour .6 to
the side, the goal at (4, 0), and includes the landing move at the
start of each flight. The two calculations below agree on all four
answers. They stop just before the final touchdown.

**Compile each timing once.** In the free disc model, give a directed
acyclic graph of position and velocity regions. Each edge specifies
the drag and push radius on each of at least two moves, all positive.
Parallel edges can take different times. No intermediate gates, clips,
rounding or resets. For a flight from (p, v) to (y, w), write d =
(y − p)/A. The [bend coefficients](evaluation/bound/bends.py) require

    a = d − v = Σ hᵢ uᵢ,       b = w − B d = Σ qᵢ uᵢ,       |uᵢ| ≤ 1.

Treat horizontal vectors as complex numbers. Rotate both demands so
a is real. The set of (Re a, Re b, Im b) at Im a = 0 is a **single
three-dimensional convex body for all pairs of states**. The rotation
is per query. No rotation of the stones or restriction to one air
heading is needed.

[Build an inner polytope](evaluation/bound/sections.py) from actual
controls. For each triangular face normalize its plane to have right
side one. A price α on a and β on b gives the upper bound

    S = Σ |hᵢ α + qᵢ β|.

The plane determines all components of the prices except Im α.
Minimize S over that component by bisection. The derivative is Im a
for pushes in the price directions. At a kink a zero-priced push can
cancel the remainder. Add the resulting points wherever S exceeds
1 + ε and repeat. Once every plane passes, the true body fits inside
the inner one scaled by 1 + ε. To recover controls inside, interpolate
one face and the origin and rotate back. The code scales a and b by
their separate maximum lengths before computing the hull.

**One price per sample.** Put a finite net in each region. A sample
must match both position and speed with Euclidean errors at most P
and V. Process the graph backwards. For each sample, take the cheapest
successor sample that fits the inner body, charging the edge duration.
Save that successor. A fresh arrival between samples can query just
its outgoing edges and reuse every later table. The outer pass uses
the same calculation with each face's right side replaced by S + M,
where primes denote errors at the destination and

    M = |α − B β| (P + P′)/A + |α| V + |β| V′.

Rounding both ends of any feasible flight changes that score by at
most M, even when the rotation uses the rounded demands. Thus any
continuous route survives the outer pass. Conversely a route using
at most fraction ρ of each push survives the inner pass whenever
ρ S + M ≤ 1 on every face it encounters. The same sample serves both
incident flights. **The strength allowance is paid once regardless
of depth.** There is no corresponding bound on extra ticks without
slack. The code uses floating point throughout, so the numerical
intervals are not certified.

With at most N samples per site and F faces per timing, after compilation
each pass costs O(F N²) per edge and stores O(N) prices and links per
site. The grid can be expensive. Halving both spacings in four dimensions
can multiply the pair count by 256. No complete route has to be tried
before the pass finishes.

**Which speeds to sample?** On level stone use launch (.546, .3274)
and air (.91, .026), 12 ticks per jump, no runs. Start at rest. Require
a footprint within .76 per axis before each touchdown, .40 on the goal,
with speed components within .30. A zero final push stays over the goal.
Visit increasing x only. Even at .30 the span is below 5.888 blocks.
At each site take three equally spaced positions per axis and seven
speeds per axis. Moving just the two outer speeds from ±.30 to ±.25
keeps the worst error at .05 per speed component. It supplies a speed
that can sustain four-block skips. On 64 columns it cut the inner
time from 468 to 396 without increasing the 441 samples per stone.

Put a pair every two blocks, with z drawn from {−2, −1} and {1, 2}.
End with a single stone at z = 0. At ε = .025 both passes agreed on
36, 60, 108, 204, 396 and 780 ticks for 4, 8, 16, 32, 64 and 128
columns. The last three used 244, 500 and 1,012 edges, with 24,348,
49,169 and 98,681 finite inner prices. The [169 forks](#can-every-choice-of-fork-be-optimal)
gave 4,080 in both passes. On 64 columns shifting sideways by ±1 each
time the passes gave **396 to 408**, leaving one jump open. The
uniform grid took 468 there too. Add just two more speeds (.25, ±.05)
at each position, for 459 samples per stone. This closes the interval
at 396. The additional samples target the direction of this course.

**Spend samples on turns in every direction.** Use the centers of
the 6 × 6 speed cells instead of the 7 × 7 corners. Every point in
a cell is still within .05 per axis of its sample. Include rest and
speed .25 along each signed axis. With nine positions and 41 speeds
this gives 369 samples per stone. Both passes now give 396 on the
shifting row, without preferring east.

Try 32 columns with the same two choices of side. Before placing
each pair, shift the center line by −1, 0 or 1 with equal probability.
End on that line. Against the 441-sample grid with the two outer
speeds moved inward, the smaller grid saved one jump on 19 of seeds
0–31 and lost one on seed 31. On seeds 32–63 it saved a jump on
11 and tied the rest. The outer pass gave 204 on all 64. The smaller
grid found 204 on 29 and 216 on 35. Equal worst rounding error does
not mean the same endings survive.

**How much slack does the guarantee need?** On a flight between
ordinary stones here, the largest M is about 1.225. The sufficient
condition above gives no uniform guarantee at this resolution.
Dividing both grid spacings by 16 would suffice for flights using
90% of their push, since the minimum of (1 − M/16)/S is above .903.
This calculation scales the errors alone. It does not build the
enormous finer grid. Agreement of the two passes on a particular
course is much more informative at practical resolutions.

Run `python evaluation/bound/test_sections.py` with NumPy and SciPy.
With `//evaluation/plan` built it also refits headings for **one**
returned schedule per replay using the [coupled solver](evaluation/bound/coupled.py).
Stride reached 108 and 396 on the 16 and 64 column courses, both
408 and 396 with sideways shifts and 4,080 on the forks. Give a directory
argument to save the courses with the new controls. Minecraft 26.4.1
matched all 73 saved routes, including the 64 on the smaller grid
with random center shifts, for 23,844 ticks. The horizontal bounds
do not apply to Minecraft. The live planner is unchanged.

### Steering between wall corners

On the [slalom](evaluation/challenges/jumps/wall/slalom.course), going
around the same end of every wall looks short. It takes the player
off the floor. Keep only corners where the footprint can overlap the
floor. The planner now alternates sides and finishes in 116 ticks at
step 1,217. This is a first route within a short search. The 73-tick
record still runs around the outside, jumping over the void.

On a rectangular floor the [planner](engine/src/search/approach/shadow/corners.rt)
widens walls by half a player plus clearance, then joins visible corners
with straight segments and searches this graph by A*. Try successive
sprint jumps with any remaining ground ticks first or last. For frequent
sharp turns, run the whole way to keep the stronger ground steering.

For each schedule, divide the line in proportion to distance traveled
at full speed. Each move picks the side of each wall with the most
clearance for **both** endpoints. This lets either horizontal axis move
first. The [heading fit](#fitting-the-headings-of-a-whole-chain) can move
freely within these limits. In particular it need never visit a corner.
The line can pick the wrong corridor or a schedule with too little time
to turn. Only the replay counts.

Generate 100 mazes and 100 pillar layouts with [routes.py](evaluation/challenges/make/routes.py),
using Python Random("weave/maze") and Random("weave/pillars") respectively,
taking the first 100 calls to each generator without filtering on success.
At a planner limit of 100,000, stop after the straight and corner attempts,
with up to 40,000 steps in all. To follow the line directly, point each
push along its assigned segment, keeping the same timing choices and replay.

| Steering | Mazes finished | Pillars finished |
| --- | ---: | ---: |
| Follow the line directly | 45 | 57 |
| Fit headings, running only | 100 | 100 |
| Fit headings, also trying jumps | 100 | 99 |

Trying jumps saved 733 ticks on the 99 shared pillar finishes.
With the rest of the planner enabled all 200 finished, up from 194 at
`7225329`. On those 194, total ticks fell from 23,386 to 20,611, with
four routes longer. Minecraft 26.4.1 matched the 199 finishes from
the combined fit, the twelve open maze and pillar courses, the slalom
and the [three-wall test](engine/src/tests/search.rt), 23,035 ticks.

A short budget can run out before the ordinary search gets a chance.
At 20,000 steps the generated mazes went from 24 finishes to 82 and
the pillars from 81 to 68. On the open set the planner gained five
mazes and the slalom, from 327 to 333 of 484. On heldout it gained
three mazes and lost two pillar layouts, from 98 to 99 of 130.

At four million steps, the same 462 open courses finished. Against the
records at `7225329`, excess on mazes fell from 20.4% to 10.8% and on
pillars from 7.1% to −0.8%. On heldout the same 125 of 130 finished,
with overall excess falling from 7.0% to 6.6%.

### Four headings on a staircase

On the [rod slalom](evaluation/challenges/jumps/chain/rod-slalom.course)
the player starts steering for the next rod **before landing on this one**.
Repeat the course up to height 256. Rise i is at (2i, i, ±1), starting
positive and alternating. Use stone for the first four rises and the goal,
upright end rods elsewhere. Jump every nine ticks. Minecraft 26.4.1 matched
all 2,304 ticks, and all 90 on the short course. At four million steps the
planner at `27ca0af` found 93 on the short course. Stride's
[general bound](engine/BOUNDS.md) at that revision gives 90 on the short
course and 2,304 on the long one at a budget of 20 million moves.
This is evidence for optimality. The bound relies on a tested list of
possible moves.

The [generator and integer checks](evaluation/bound/test_slalom.py) use
one repeated pattern. Count push directions, measured from east toward
south in 65536ths of a turn. Use 11005 for three ticks, 6157 for two,
−2861 for two and −10832 for two. Negate on even jumps. From rest replace
the first three ticks by 5100 to center the oscillation. Launch with
`wrj`, then hold `war`. Keeping the push direction through the key change
requires turning the view by 45°.

There is little room for error. Change only the opening three ticks on
the short course. Table indices 5098 through 5101 all finish. At 5097
the player misses rod seven. At 5102 the player misses rod six.
Minecraft matched all six replays. A table step is about 0.0055°.

**How to find it.** Score each displacement by (1, ±λ), changing sign
on the landing move since the footprint must already overlap by then.
Carry this price back as q ← score direction + drag × q, reflecting z
between jumps. The error contracts by 0.546 × 0.91⁸ per jump. Multiply
each price by the push strength, 0.3274 at launch and 0.026 thereafter.
For each of the 56 ways to split nine ticks into four runs, aim along
each run's sum and add up the lengths of those sums. Take the best split.
Tuning λ for two blocks of forward travel per rise gave 3.638. The
opening angle and this single tradeoff suffice for the entire route.

**Four runs suffice and three fall short in a horizontal model.**
A run holds a single push direction for consecutive ticks. Start at rest,
fix the same schedule and use exact drag 0.546 on launch and 0.91
otherwise. Allow any strength up to 0.32751 and 0.02611 respectively,
including zero. Allow speed below 0.003 to reset. Ignore clipping and
rounding. Require the center within 0.425 of each rod center on both
axes just before landing. The four-run witness fits with rational pushes.
Three runs per jump fail even when every jump gets its own angles,
strengths and run lengths.

**Why a reset cannot help between rods.** Speed before landing stays
below 0.31 by induction. Each chord from one pre-landing position to the
next needs at least 1.15 along each axis. Suppose speed resets after a
launch or any of the next seven moves. From the first such reset, bound
move lengths backwards by dividing the speed bound by drag, then adding
the push limit to bound incoming speed. Bound the rest forwards from
zero. Even adding 0.31 + 0.02611 for the previous landing move leaves
the chord too short in all eight cases. A reset after the landing move
itself would make that move shorter than 0.003/0.91. Working back from
there on the preceding chord and forwards on the following one leaves
each less than 1.575 along x, yet together they need 3.15.

Score the displacement from rod i to rod i+1, for i = 5 through 254,
by (1, ±3.6) toward the next rod, times min(1, (i−4)/8, (255−i)/8).
These weights sum to 243. Each sideways move needs at least 1.15.
The forward errors telescope, costing at most 0.85 since the weights
rise once and fall once. Hence the score must reach

    243 × (2 + 3.6 × 1.15) − 0.85 = 1491.17.

Carry those prices back exactly from zero at the end. For any common
direction the best strength on each tick is full or zero. Enumerate
the subsets of active ticks in each run, taking the largest length of
their summed prices. Through the landing on the first rod allow every
possible reset by allowing a free speed correction of length up to 0.003
each tick. Even the best of all 28 splits per jump gives less than 1489.569
in total. This separates the two steering families on one schedule.
It does not certify the fastest time in the game.

### Only two turns feel each push

For a **fixed horizontal schedule**, the whole path through prescribed
points can be written without any velocity variables. Let each tick move
by v + r u, then set v to k times that move. The push radius r is positive,
drag k is nonnegative and the two-dimensional control u can have any length
up to ρ. Minimize ρ. A scheduled speed reset can use k = 0. This leaves
out rounding, obstacles, key choices and deciding when a reset is legal.

For positive drags there is a simple picture. Give each tick a duration
equal to the product of all preceding drags. With that clock a coasting
player draws a straight line. A push changes its slope by r u divided by
that tick's duration. Take chords between successive checkpoints. A push
can affect the change of slope at either end of its chord. Every later
chord gets the same added slope, which cancels in the difference.

**Compute it locally.** Start a new clock at each checkpoint. Within one
leg, work back from (a,b) = (0,1), replacing it at each tick by
(1 + k a, k b). A push here adds a r u to displacement and b r u to
exit speed. Call the first tick's pair A,B. It also multiplies incoming
speed. Write Dᵢ for displacement on leg i and define

    zᵢ = Dᵢ/Aᵢ − Bᵢ₋₁ Dᵢ₋₁/Aᵢ₋₁     (subtract initial speed on leg 1)
    h = r a/A                       q = r (b − B a/A)
    zᵢ = Σᵢ h u + Σᵢ₋₁ q u.

Each sum uses the ticks in just the indicated leg. Indeed, exit speed is
B D/A + Σ q u. Substitution gives the last equation, and meeting every
equation recovers every D in order. The [checked algebra](engine/proofs/Shapes.antt)
covers cancellation and a directional upper bound across two legs.
The [rational implementation](evaluation/bound/bends.py) and
[tests](evaluation/bound/test_bends.py) also cover the constructions below.

**How much steering is enough?** Write U = Σ h, V = Σ q on each leg.
The ratio b/a cannot decrease going forward, by the backward recurrence.
So q starts at zero and stays nonnegative. Each bend separately fills
a disc of radius ρ Kᵢ, where Kᵢ = Uᵢ + Vᵢ₋₁ and V₀ = 0. Adjacent discs
share controls. To steer independently, maximize F = Σ h s subject to
Σ q s = 0 and −1 ≤ s ≤ 1. Start all s at 1, then reduce them from the
last tick back until the sum vanishes. This spends the least h per q
first, since q/h is nondecreasing. The first push remains available,
so F > 0. Controls s zᵢ/Fᵢ give exactly zᵢ and leave zero for the next bend.

Set C = max Kᵢ/Fᵢ. For finitely many possible points at each checkpoint,
minimize γ = max ‖zᵢ‖/Kᵢ. A dynamic program keeps only the best value per
pair of consecutive points. With m levels of at most b choices this takes
O(m b³) transitions. For the true minimum strength over all these paths,

    γ ≤ ρ* ≤ C γ.

Using the [turn bound's](evaluation/bound/separate.py) radii, take a jump
and seven air ticks to the first point, then an air tick, a jump and seven
air ticks thereafter. C < 1.471 for any length. This is close to sharp.
For identical nine-tick legs prescribe alternating bends of length Kᵢ on
one axis. Each alone fits at unit strength. Score them with alternating
signs. Each internal leg earns at most ρ Σ |h − q|, the last at most ρ U.
Already on 1,000 legs one needs ρ > 1.470. These are freely placed points.

**Even varying leg lengths admit a uniform C.** Suppose each k ≤ d < 1
and 0 < r₀ ≤ r ≤ R. In a leg of n ticks, qⱼ ≤ qₙ (R/r₀) dⁿ⁻ʲ.
Indeed bⱼ ≤ bₙ dⁿ⁻ʲ and the factor 1 − (B/A)(aⱼ/bⱼ) increases
with j wherever bⱼ is positive. Zero b gives zero q.
Choose M ≥ 1 with (R/r₀) dᴹ/(1−d) ≤ 1. All ticks before the last M
together contribute at most qₙ. The greedy construction therefore
changes at most M signs. Each h ≤ R/(1−d), so U−F ≤ 2M R/(1−d).
Also V ≤ R d/(1−d) and F ≥ r₀ by using just the first push.
Hence C ≤ 1 + (2M+d) R/((1−d) r₀). This loose bound needs no pattern
of jumps, or even a maximum time between checkpoints.

**A short window suffices with slack.** Fix one consistent sequence of
points. Suppose every window of w consecutive bend equations has a
solution at strength L, free to use all pushes in those equations. Include
windows overhanging either end, restricting to existing equations. Sum
the solutions, keeping a leg only when its two bend indices i,i+1 are
both in the untrimmed window. Each leg contributes w−1 times. Each bend
was solved w times. The only missing terms are its h sum from the window
ending there and its previous q sum from the window starting there.
Their sum has length at most L Kᵢ. Fill this deficit independently with
the s above, then divide all controls by w. Thus

    L ≤ ρ* ≤ (1 + (C − 1)/w) L

where ρ* here fixes the points and L is the largest local minimum.
Five bends cost at most 9.42% extra on the rises above, however long
the route. This argument requires shared target points, even where two
windows could each pick a different corner of the same block.

**Branching with arbitrary precision.** One can also avoid the exponential
cost of remembering w choices. The only unknown carried by a leg is
c = Σ q u / V (use zero if V = 0), of length at most ρ. Round each c with
error e of length at most δ. On leg i change every control by

    eᵢ − (s/Fᵢ) (Vᵢ₋₁ eᵢ₋₁ + Uᵢ eᵢ).

This changes the q sum by Vᵢ eᵢ and the h sum by exactly −Vᵢ₋₁ eᵢ₋₁.
All positions survive. Peak strength increases by at most (1+C)δ, once
for the entire route. For γ > 0 cover the disc of radius C γ with a
grid of accuracy δ = ε γ/(1+C). For γ = 0 coasting suffices.

Keep the last pair of points and one grid value. For each transition
minimize peak strength on **one leg**, with h sum zᵢ − Vᵢ₋₁ cᵢ₋₁ and
q sum Vᵢ cᵢ. This is a convex disc problem. Minimize the largest transition
cost by dynamic programming. A grid has O(ε⁻²) entries for bounded C.
With exact local solves the result is within 1+ε of optimum in
O(m b³ ε⁻⁴) transitions. Solver accuracy is separate. The point choices
must be finite. For boxes, moving each checkpoint by at most η changes
each bend by at most 2η (1/Aᵢ + Bᵢ₋₁/Aᵢ₋₁), omitting the previous term
at the start.
Dividing by Fᵢ bounds the extra strength to repair it. So a mesh inside
each box gives an additive error bound independent of the number of boxes
when those coefficients stay bounded. The grid algorithm is a consequence
of the construction. The code tests the repair and implements the cheaper
single-bend dynamic program.

### Can every direction fit and the turn still fail?

**Yes, even with the same landing points in every projection.** Jump on
ticks 1 and 10. Use the [horizontal model](evaluation/bound/separate.py)
from rest, with drag .546 and push radius .32751 on launch and .91 and
.02611 in air. The windows at ticks 8 and 17 are squares of half-width
.80001 centered at (2, 1) and (0, 5). On any one axis through the origin
we can hit the projections of (1.201, 1.463) and (.799, 4.201) with less
than .997 of each available push. Yet the windows require

    3 x₈ − x₁₇ + 2 z₁₇ ≥ 11.19994.

Even allowing speed to reset at will, the score is below 11.103.
With no resets the minimum peak fraction of the available push lies
between 1.019639 and 1.019641. One window alone cannot do this. Its
reachable set is a disc, so a missed box has a separating axis.

**On the [384 three-rise layouts](#three-landings-can-disagree-even-when-every-pair-works),
testing every fixed axis rejects only 20 schedules.** Those same 20
already miss a single checkpoint. Sharing the horizontal push
rejects 94 of the 384. All other 290 fit, including the 26 previously undecided.
Keep the launches fixed on ticks 1, 10 and 19 throughout.

To check infinitely many axes, send a full scalar impulse from tick j
and record the positions at all checkpoints as column Cⱼ. On a given
horizontal axis the reachable tuples are sums of segments [−Cⱼ,Cⱼ].
For boxes add the projected half-widths as independent segments along
the coordinate axes of this tuple space. The projected centers must lie
in this polytope. Its facet normals p are perpendicular to enough
independent generating segments to span the facet. Take a perpendicular
to each column for two points, or cross each pair for three boxes.
The latter gives 101 distinct lines.

Each normal allows Σ |p·Cⱼ| for the pushes. Combine the prescribed
horizontal points with weights p and take the length to find the worst
projection. For boxes, combine the centers instead and take the distance
to a square about zero of half-width .80001 Σ |pᵢ|. This is equivalent
by separation, since the combined vector has to fit in that square plus
the allowed disc. The [tests](evaluation/bound/test_coupled.py) check
these comparisons by squaring, with no sampled directions or resets.

**Two prices per landing solve the shared problem.** Use the
[bends above](#only-two-turns-feel-each-push). Give bend i a vector price
pᵢ, with zero prices past the end. A push in leg i earns according to
h pᵢ + q pᵢ₊₁. A displacement earns according to
dᵢ = (pᵢ − Bᵢ pᵢ₊₁)/Aᵢ, so a position earns wᵢ = dᵢ − dᵢ₊₁.
From rest at the origin, for centers cᵢ and half-width vectors rᵢ,
strength ρ suffices exactly when every such choice satisfies

    Σ (wᵢ·cᵢ − |wᵢ|·rᵢ) ≤ ρ Σ ‖h pᵢ + q pᵢ₊₁‖.

Here |w| takes absolute values coordinate by coordinate. The left side
minimizes over all window positions and the right maximizes over all
pushes. These are compact convex sets in bend space. If disjoint they
have a strict separating price. Each first push affects just its own
bend, so every nonzero price has positive total push value.

**How wrong can all axes be?** For fixed common points, if every
projection fits at strength L then 4L/π suffices jointly. Take any
vector prices above. In the projected problem along unit e, price each
bend by pᵢ·e. Average the resulting inequalities over the unit circle.
Each dot product on the left gets a factor 1/2, while each push price
on the right gets the mean absolute cosine 2/π. Apply the joint test.
This uses the same points in all projections. With windows the chosen
points can depend on e. Combining the x and z solutions then gives
the weaker bound √2 L for axis-aligned boxes.

The [offline solver](evaluation/bound/coupled.py) minimizes ρ with
a log barrier on each disc and each window coordinate. Each Newton
step eliminates each push and each coordinate separately. A push
couples neighboring bends and a position couples three consecutive
bends, only on its own axis. With x and z interleaved, the resulting
symmetric matrix has just four subdiagonals. One shared unknown ρ
adds a row and column, handled by solving twice with the same matrix.
Thus a step costs linear work in ticks and windows. The number of steps
to reach a given accuracy is separate.

Check both sides with rationals. Any price gives a lower bound by
rounding lengths up in the denominator. Clip the proposed positions
into the boxes, repair each bend exactly with its first push, then
round the largest push fraction up for an upper bound. On the
[six-step slalom](#how-far-can-a-landing-matter) this gives
1.000527 < ρ < 1.000529. These bounds fix all drags. The 94 grid misses
also have independent integer exclusions with arbitrary resets.

**From discs to keys.** Hold strength at one and maximize a linear
reward for following the first solution's pushes. A nonzero price
including the reward sends a push to the rim. Try alternating transverse
rewards and then random rewards if necessary. Take nearby rational
points on the unit circle and check the entire trajectory again.
This step can fail. Even a single push cannot both have full strength
and stay at the origin from rest.

The [generator](evaluation/bound/test_coupled.py) includes a window to
stay outside one face two moves into each jump, and checks the goal
both before and after the landing move. All 290 witnesses use fixed
push lengths .3274 and .026, with .001 blocks to spare at the landing
windows. The same procedure fits the [256-rise rod slalom](#four-headings-on-a-staircase)
in 2,304 ticks. Round the headings to six decimal places in degrees
and use `wrj` then eight `war` per rise, without feedback. Minecraft
26.4.1 matched Stride on all 10,134 ticks of the 291 routes. The
exclusions concern free horizontal schedules. They do not rule out
wall clips, edge holds or different timings in the game.

### How many arrivals need to survive?

Fix a landing point and the next push radius R. In the free disc model,
what matters about the incoming speeds S is the **union of discs** of
radius R centered on S. Any two ways of making the same first move
leave identical place and speed. Replacing that union by its convex hull
can fill holes. Keeping a subset of the incoming speeds preserves actual
prefixes, even across different choices of ledges.

**Circles on a climb.** Aim at points *after* the landing move. Hold
one unit air direction f per jump. Use the bend coefficients from above,
including the landing tick. Set d = D/A, H = Σ h over the air ticks,
Q = Σ q over the whole jump. From speed v, the required launch push and
exit speed are

    t = d − v − H f                 v' = B d + Q f.

Every arrival from the same preceding point lies on one circle, even
when its history differs. For a launch disc the legal angles satisfy
|d − v − H f| ≤ R, an arc. For a launch of exactly R, normally only the
two endpoints survive.

Split the circle into N equal sectors. In each, keep only the least and
greatest feasible angles with their own predecessors. They can come
from disconnected arcs. For any discarded speed and any first move y
within R of it on the **next** jump, consider

    g(θ) = |y − B d − Q (cos θ, sin θ)|².

Its second derivative is at most 2 Q (R + Q). Interpolating between
the two retained angles overestimates g at the discarded angle by at
most Q (R + Q) (π/N)². At least one endpoint does as well as the
interpolation. Thus it can make y with radius (1 + ε) R if

    N ≥ π √(Q (R + Q) / (R² ε (2 + ε))).

With the [turn](evaluation/bound/separate.py) radii and nine moves per
rise, Q = 0.09312… and 14 sectors suffice for 1%. With b choices of
point per level, at most 2 N b² arrivals survive each level. Sweep each
incoming arc through the sectors for O(N² b³) work per level. The
[construction](evaluation/bound/arrivals.py) uses floating point.
[Tests](evaluation/bound/test_arrivals.py) replay the resulting controls
by the tick recurrence.

**Why the allowance is paid only once.** Run the search with the larger
launch discs. Inductively, before compressing a layer it contains a
prefix with the original exit speed and point. After compressing,
some kept prefix can still make the original next move with the larger
push. All later controls in that leg stay unchanged, recovering the
original exit speed before compressing again. This works for any length
and any branching. It assumes the same legal suffix from matching
states. It does not transfer to a launch constrained to the rim.

**What the rim costs.** On an exit circle of radius Q, take the next
push tangent to the circle, of length R. To reproduce this move from
an angle α further around, the required squared length changes by
2 Q² (1 − cos α) − 2 R Q sin α. The error is first order. On a sufficiently
short arc, spacing arrivals by a large enough multiple of ε forces
Ω(1/ε) representatives to keep every move within ε R of the rim.
An angular mesh that fine also suffices by the triangle inequality.
This concerns an arbitrary family on one circle. It explains why even
the [14-sector example](evaluation/bound/test_arrivals.py) loses a
fixed-strength continuation with 1% tolerance.

**Arbitrary air steering and landing regions.** There is a corresponding
bound without circles of exit speeds. Measure speeds in units of the
next push radius. In a cluster of centers c within 1/4 of a common
origin, put N equally spaced probes on the circle of radius 1/2. For
each probe retain a nearest center. Every unit disc contains the origin,
so it suffices to cover its boundary, extending any shorter move radially
from the origin. For y on the boundary about c, the segment from c to y
meets the probe circle at fraction λ between 1/4 and 3/4. A probe w
lies within π/(2N) of that crossing.

    w = c + λ (y − c) + e
    |w − d|² ≤ |w − c|² + η
    |y − d|² ≤ 1 + |e|² / (λ (1 − λ)) + η / λ.

The last line follows by completing the square in d − c. For a nearest
center d take η = 0. A bounded family takes a bounded number of clusters,
so O(1/√ε) representatives suffice even for arbitrary compact speed
sets. This counts stored prefixes. Finding a nearest member of a
continuous family may itself require a solve.

When both place p and speed v vary, preserve the next **two** places.
The first place and the second place minus (1 + k) times the first are

    p + v + u₁                    −k p + u₂,

where k is first drag and u₁,u₂ are the actual pushes. These two places
also determine second exit speed. Scale each coordinate pair by its own
push radius. A prefix now supplies a product of two unit discs. Cluster
both centers as above, use all pairs of probes and keep a tradeoff list
per pair. Cover squared distances to the first probe by closed intervals
of width ε/4 and in each keep a prefix nearest the second probe.
For that same prefix the display applies on both sides with η ≤ ε/4.
With N ≥ 2π/√(3ε) both squared distances are at most 1 + 2ε.
This takes O(ε⁻²) prefixes per bounded region, with no mesh on landing
positions. The [finite version](evaluation/bound/arrivals.py) visits
each prefix once, taking O(1/ε) comparisons per prefix. The induction requires at least two moves between cuts here.
Both arguments assume fixed drags, positive push radii and no rounding,
clipping or unscheduled resets. Cluster counts depend on the scaled
diameter, which can be large for weak pushes.

**These exponents are sharp for subsets covering all such moves.**
Put centers at radius r > 0, spaced in angle by a sufficiently large
constant times √ε. Each radially outward unit move requires its own
center, since a neighbor at angle α needs squared distance
1 + 2 r (1 + r) (1 − cos α). For two discs use both angular grids
independently and radii r + s, r − s with |s| ≤ r/2 in steps of 2ε.
Changing s makes one required move too far even if the angles agree.
This gives Ω(ε⁻²) necessary pairs. For positive first drag the center
map is invertible. Such small families fit in an open set reached by
two free pushes. These are worst cases for preserving all continuations
of an arbitrary family, not lower bounds on solving a given course.

**What survives in Minecraft?** The [climb search](engine/src/search/legs.rt)
tries two semicircles, at most four arrivals per pair of centers, each
with a parent and both headings. It pays a step to test the ring from
an incoming speed and one per turn tried, then a step per tick to replay
the first surviving line. It tries only full-strength launches, so this
is a guess. On [braided stairs](evaluation/challenges/jumps/chain/braided-stairs.course)
the replay switches lanes on rises 2, 10 and 13. It takes 153 ticks,
first found at step 969. At 20,000 steps the previous planner took 154.

Generate stairs with x = 2i on rise i. Start z at zero on rise one,
then add randint(−2,2) each rise. Offer z − d, z, z + d except at the
goal, which has only z. Restart Python Random(225) for each (length, d)
and draw 24 courses in sequence. Against `27ca0af` at 100,000 steps,
both versions finished all 72. The table counts finishes in exactly
nine ticks per rise. This is a target schedule, without an optimality
claim.

| Rises | d | Before | After |
| ---: | ---: | ---: | ---: |
| 80 | 2 | 6 | 24 |
| 100 | 2 | 4 | 24 |
| 100 | 3 | 2 | 20 |

The 100-rise courses exceed the old 256-block cutoff for fitting a
climb. The 80-rise courses fit under it. Minecraft 26.4.1 matched all
72 final routes and braided stairs on all 60,639 ticks.
At 50,000 steps the two planners finished 15 and 46 of the 72.
The opening approaches share a fifth of the budget, capped at 100,000
steps. The search through centers can run out just before replay.

How much does keeping different arrivals help? Run the
[offline calculation](evaluation/bound/arrivals.py) with the turn radii,
nine ticks, rim launches and two sectors. Keeping just the fastest exit
per pair of centers reached the final center on 33/72, keeping the
greatest x speed gave 27, and retaining both ends of each semicircle
gave 68. These count model trajectories before replay.

On 9, 17 and 33 rises with both spacings at 20,000 steps, finishes went
from 126 to 144 of 144 and on-schedule finishes from 112 to 142.
Thirteen routes got shorter and one got longer. On the 384
[branching climbs](#choosing-a-staircase) below, two 297-tick routes
got longer at that limit. A failed attempt through centers spent 26
and 14 steps respectively, enough to crowd out the last solve.
At 100,000 steps neither shorter set changed any finish time.

Including braided stairs, both planners finished 345/460 open courses
at 20,000 steps and 436/460 at four million. On heldout the new one
finished 101/101 at four million, 3.2% over recorded times.

### When can we keep every arrival as arcs?

On the landing circles above, keep the **set of air headings** for each
pair of points. With a launch disc, two closed arcs per triple of
successive points suffice, however many gaps the incoming set has.
For b choices per level this takes at most 2b arcs per final edge.
Even an arbitrarily narrow band of launch lengths from R to R + δ
gives a bound independent of climb length on nine-move rises.

With launch length fixed at R, just aiming two blocks east on every
rise gives **2ⁿ distinct speeds after n rises**. Each has a next
point that only it can reach. Even using only integer points, eight
different endings require all eight speeds after three rises. Keeping
four individual players there must lose at least four of those endings.
The separation survives squares of half-width .0001 around every point.

The [proofs](evaluation/bound/ARCS.md) use one air heading per jump,
real steering and prescribed points after landing. The [tests](evaluation/bound/test_arcs.py)
check the eight endings with rational arithmetic. On the 72 climbs
above, the [floating calculation](evaluation/bound/arcs.py) reached
71 final centers both with a disc and with launch lengths between R and
1.01 R. The largest number of connected arcs on one edge was one and
23 respectively. Both missed rise 35 on the twentieth 100-rise climb
with spacing three. These are horizontal model results. The search
still has to replay legal inputs.

### Solving a long climb in short stretches

The [planner](engine/src/search/plan.rt) now rewards slight sideways progress
at intermediate ticks as well as forward progress at the end. That gives
early pushes a direction even when the last landing fixes the endpoint.
Fit four jumps, play two and start again from the real player. Also try
fitting three and playing one on the fastest schedule. This bounds the
size of each solve. For a given choice of ledges and timings, the number
of solves in this pass grows at most linearly with the number of jumps.
Each window still scans the limits and there can be many choices of
ledges. Short climbs can still fall back to fitting the whole remaining
climb at every tick.

- **Why keep the feedback and the weak keys?** With the same two passes
  through the three-rise grid at 20,000 steps, fitting toward positive x
  then following the proposed pushes gave 249 finishes within 28 ticks.
  Correcting toward each next position gave 277. Forcing the strongest
  keys throughout gave 245. In the disc model, moving three weak pushes
  to put one on the rim can still leave the other two between key strengths.
- **Why overlap?** Generate 24 climbs at each of 8, 12, 16, 24, 32, 48 and
  64 rises. Use Python Random(9158) in that order, drawing x then z with
  randint. First jump 1 to 2 on each axis. Thereafter go 2 to 3 along x,
  alternating −2 to 0 and 0 to 2 along z. At 100,000 steps on the 64-rise
  group, fitting two jumps and playing both gave no 576-tick finishes.
  Neither did one solve over the entire climb. Four at a time, playing
  two, gave 14. Three at a time, playing one, gave 20. Trying both cuts
  gave 22. The earlier planner reached all 24 goals, taking 626 to 691
  ticks. The two remaining times were unchanged. A missed cut need not
  mean an impossible climb.
- **At equal budgets** on the 384 three-rise layouts, 343 finished within
  28 ticks at 20,000 steps, up from 219. Of the 369 previously solved,
  157 got shorter, six longer and none were lost. Two more finished.
  The advantage shrinks with more time. At 100,000 steps on the same
  grid six got shorter and nine longer.
- **Changing direction.** On 384 further climbs with 4, 8, 12 or 16 rises,
  random side steps of up to two blocks and all four main directions,
  358 finished in nine ticks per rise at 100,000 steps, up from 55. Both
  planners reached every goal.

Minecraft 26.4.1 matched 1,307 generated routes on all 108,453 ticks.
Those are the 755 finishes at 20,000 steps on three to seven rises and
all 552 finishes at 100,000 on the two other samples.

### Choosing a staircase

On [three staircases](evaluation/challenges/jumps/chain/three-staircases.course)
there are 3¹⁶ ways to choose one ledge at each height. Trying them in order
barely changes the top half. Rank them by the sum of squared distances
between centers. Keep the best three prefixes per ledge and follow their
parent links from the goal. With b choices per level this scores at most
3b² links per level, then sorts the arrivals at each ledge. The 153-tick
route first appeared at step 1,994 instead of 12,284 on a 20,000-step run.

Why use distance after deriving the bend equations? A block gives a choice
of points, and the game can clip movement on the way. On 120 six-rise
climbs with two mirror-image choices at the third rise, choosing a single
prefix by the sum of fourth powers of normalized bends between centers
gave 40 finishes in 54 ticks. Using distances alone gave 45 and trying
both gave 50. On longer branches, scoring the minimum bend over triples
of rectangles also lost to keeping several routes to the same ledge.
These trials used `f70e3b1` and a limit of 20,000. Only replay chooses
a winner. A bad score never rules out a route in the general search.

On 384 branching climbs we compared against `aa18465`. The target
schedule takes nine ticks per rise. A faster route may exist in the game.

| Step limit | Finished before → after | On schedule before → after | Shorter | Longer |
| ---: | ---: | ---: | ---: | ---: |
| 20,000 | 307 → 313 | 162 → 232 | 79 | 2 |
| 100,000 | 353 → 353 | 190 → 268 | 89 | 4 |

Shorter and longer count common finishes. At 20,000 steps the new planner
gained eight finishes and lost two. At 100,000 the same courses finished.
In one missed 33-rise case the old 297-tick route followed a side lane.
Over 57 million ledge sequences had cheaper center scores. Keeping
a few more prefixes would still miss that line.

To reproduce, use Python Random(2105), in order by family below, then
5, 9, 17 and 33 rises, 24 trials each. Draw x sign by choice([-1,1])
and whether to swap axes by randrange(2), applying both at the end.
From (0,0) add randint(1,2) on x the first time, then randint(2,3),
and always randint(−2,2) on z. At each new point except the goal add
the offsets for that family in order, drawing x before z.

- (0,−6), (0,6)
- (randint(−1,1),−3), (randint(−1,1),3)
- (randint(−1,1), choice([-2,2]))
- (choice([-2,2]), choice([-2,2]))

Move any point directly above spawn in the first two rises to z = 3
before reflection and swapping. On 192 further staircases switching
the main axis every three jumps, 108 finished on schedule at 20,000
steps, up from 84. Minecraft 26.4.1 matched all 824 finishes from the
new planner across these three runs (111,468 ticks).

### One failed turn on many staircases

Take three successive blocks on a climb of one rise every nine ticks.
Try offsets (2, −4) then (2, 4). Each gap fits in isolation. Give the
player any speed up to 0.305 at the first checkpoint and even allow
full speed resets after any move. Writing z₀, z₁, z₂ for positions just
before the three landing moves, the boxes require

    z₀ − 4 z₁ + 3 z₂ ≥ 9.59992.

The [integer check](evaluation/bound/turns.py) gives at most 9.47804.
The coefficients sum to zero, so the starting location drops out.
Allow 0.80001 on each axis at each block. For **any** successive block
offsets a and b, in either horizontal axis, we must have

    |3 b − a| ≤ 15.

The reversal scores 16. Change only the second offset to (2, 3) and a
rational flight fits. This is the [free horizontal model](engine/BOUNDS.md#reuse-a-failed-turn)
on stone. Clipping, sneaking and changing the jump schedule are outside it.

On [three staircases](evaluation/challenges/jumps/chain/three-staircases.course)
there are 43,046,721 choices. Checking the start and gaps of one or
two rises leaves 1,136,689. This one inequality leaves 222,664,
including the recorded 153-tick route, which alternates z = 1 and 0.
It also rejects 119 distinct turns up to reflections and axis swaps,
all of which pass the three pair tests.

**One inequality can finish the count.** Put block i at x = i, y = i.
Use z = 0 on the first two rises, either 0 or 5 for the next 64 and
only 5 on the last. A single crossing needs 3.39998 blocks along z
between footprints and a fresh arrival can cover 3.41668. The same
pair checks leave all 2⁶⁴ sequences. But the first change of lane
always has a = 0, b = 5 along z. Its [cut](evaluation/bound/test_turns.py)
is |4 b − a| ≤ 19, violated by one. No sequence survives. Reversing
the order of the two offsets, crossing first and then going straight,
does fit locally. Every triple of heights in isolation offers a way
through, even just by staying in one lane.

**The limit of one inequality.** The 93 possible individual offsets
give 1,132 turns up to symmetry. Of those, 790 have a rational local
flight and 328 admit a separating linear score. The other 14 fit a
convex combination of flights but no single flight. For example, take
(−5, −1) then (1, −3). Weigh the three positions in order, counting
moves from the first checkpoint. Leave every other reset optional.

| Reset after move | Position weights | Required | At most |
| --- | --- | ---: | ---: |
| 9 | (7,1), (−7,0), (0,−1) | 26.19984 | 26.18004 |
| 10 but not 9 | (6,1), (−6,0), (0,−1) | 22.79986 | 22.76452 |
| Neither 9 nor 10 | (21,2), (−22,0), (1,−2) | 75.59952 | 75.59904 |

The [tests](evaluation/bound/test_turns.py) check all turns, including
those that pass.

On 384 more climbs generated as in [Choosing a staircase](#choosing-a-staircase)
with seed 4331, the reversal inequality reduced the count after pair
tests on 249. All turn checks together reduced it on 330, with a median
ratio of 2.36 between the pair and turn counts across all 384. Every
course still had candidates. These are counts of sequences, not savings
in planner time. The planner already ranks prefixes without listing
every sequence and can spend an extra tick on a run.

### A complete test for a local turn

Once resets respect the 0.003 cutoff, the distinction between keeping
and discarding small speeds **does not change which of the 1,132 turns
fit**. This holds for the integer block offsets and two nine-move chords
above, with free starting position in the first box, speed up to 0.305,
and disc pushes. It is a statement about existence. The same control
can still land in a different place when a speed resets.

The [19 inequalities](evaluation/bound/turns.py) exclude 388 turns even
allowing an optional reset at every speed up to 0.003. The other 744
each have a [rational witness](evaluation/bound/test_turns.py) with
resets disabled and one with resets required below 0.003. This closes
both sides of the test. It also eliminates all 14 cases that needed
splitting with arbitrary resets, plus 46 that previously fit.

The first inequality alone rules out 246 turns, up from 119. On either
axis it is

    |3 b − a| ≤ 13.

The margin is small. Including the three footprint allowances the
[reset calculation](engine/BOUNDS.md#price-the-speed-about-to-be-discarded)
gives less than 13.99879. Offsets −2 then 4 score 14 and fail. With
arbitrary resets even the whole two-dimensional turn (−2, 0) then
(4, 0) fits. The other direction is sharp too. Offsets (−1, 0) then
(4, 0) score 13 and fit.

On the same 384 climbs as above, the 19 inequalities reduce the count
after pair checks on 331 courses. The median ratio rises from 2.36 to
2.48. Compared with the full arbitrary-reset test, 82 counts get smaller.
Every course still has candidates.

The finite catalog is complete only for those two chords. A longer
route still needs a common arrival across overlapping turns. The
classification also assumes no wall contact, no edge holds, no rounding
and no change to jump times. The planner uses none of these inequalities
to reject game routes.

### How much of a staircase must we remember?

**No finite automaton decides which climbs fit.** Even with only two
offsets, (2,2) and (3,3), one infinite climb has a different set of
possible continuations after every rise. Even at **the same block on
the same rise**, arbitrarily many histories can be distinguished by
what comes next.

Use the [turn model](evaluation/bound/turns.py) from rest, with real disc
pushes, stone drag and a box of radius R = 0.80001 on each axis at tick
9n−1. Ignore clipping and rounding. Write c for the block at (c,c) and
2 or 3 for the offset along both axes. Push at full strength along the
positive diagonal throughout. Let sₙ be either coordinate at checkpoint n.
Nobody can get (x+z)/2 above sₙ. Project onto the unit diagonal. Each
push adds at most its radius and each drag is positive. Even a free
reset to zero leaves speed below the straight flight's positive speed.
That flight stays above the 0.003 cutoff after every move.

Along this line, one nine-move leg with incoming speed v gives distance
D + A v and exit speed W + B v. All four coefficients are rational,
with B = 0.546 × 0.91⁸. The first checkpoint speed is below V = W/(1−B),
so speeds increase to V. The coordinate gain per leg rises from 2.14075…
to

    α = (D + A V)/√2 = 2.41595051…

which is irrational. The first coordinate s₁ is about 1.34416. Choose
c₀ = 0 and cₙ = floor(sₙ + R). These blocks fit since 2R > 1, the first
is 2 and each subsequent offset is 2 or 3. At **every** length n this
one climb reaches the furthest possible diagonal block.

Its offsets cannot be eventually periodic, since cₙ/n tends to α and
a repeating pattern has rational mean. Thus after any two different
prefixes the two tails have a first disagreement. Take the continuation
through that disagreement ending in 3. It fits one prefix. After the
other, it overshoots the furthest possible block by one. An automaton
in the same state after both prefixes would have to answer both alike.

In fact the language is not even context-free. Otherwise its restriction
to these two offsets would be context-free too. By Parikh's theorem the
pairs (length, final coordinate) would form a finite union of base points
plus nonnegative integer combinations of period vectors. The limiting
upper ratio of coordinate to length would be the largest period slope,
rational. Each nonzero period increases length since coordinate is at
most three times length.

**Meeting on one block.** At any rise m through block b, the coordinate
average is at most b + R and diagonal speed at most V. Thus t rises
later the block can be at most b + F(t), where

    F(t) = floor(2R + α t)     for t ≥ 2.

Set F(0) = 0 and F(1) = 3 so the first two offsets are both 3.
Pick any finite number of different ages d ≥ 2. As before, the tails
of F's offsets starting at those ages differ pairwise. Take a finite
horizon covering their first disagreements. We will realize all those
tails through that horizon from one block K = floor(sₙ) − 1 at rise n.
For each age take

    m = n − d,     b = K − F(d).

Arrange to reach coordinate b + R at m. The required loss sₘ − b − R
is between 0 and 3 for sufficiently large n, since sₙ − sₘ tends to
α d from below. Scale all pushes through checkpoint 20 by one common
factor, then push fully. The loss varies linearly and a factor of 0.935
already loses more than 3 since s₂₀ > 46.8. So the first block can still
be 2 and each subsequent coordinate gain stays between 2 and 3.

Through m−2 use the floor of the new coordinate plus R. The last such
block is b−4, since the last two gains tend to α. Use b−2 and b next,
then b + F(t). These fit for large m. Relative to b the coordinates
at m−1 and m+1 tend to R−α and R+α. At every fixed t ≥ 2 they approach
R + α t from below, and 2R + α t is never an integer. Only finitely
many t are needed. Each history now reaches K and attains its own upper
bound at every subsequent rise through the horizon. The same first
disagreement distinguishes them.

**A finite example.** The [rational check](evaluation/bound/test_turns.py)
gives 100 such histories at (311,311) on rise 130. Take ages 2 through
101. The check constructs rational pushes through rise 254 and verifies
every landing. All 100 strings of 124 further offsets differ. Even starting
checkpoint 20 with zero speed, the remaining loss against steady travel
after m−2 ≥ 27 is at most A V B⁷/((1−B)√2) < 0.0001. This covers both
the approach to b and every floor through t = 225. These are bounds on
exact recognition in the continuous model. They do not require keeping
100 players in a search or imply that the game admits these flights.

### Even an extra tick and the exact block do not bound memory

Suppose a checker reads one offset at a time. Give it the current
block and rise, total length and final block for free. Allow different
rules at every location and length, and even nondeterministic guesses
(accept if any path accepts). How many distinct control states must
it have **at a single block and rise**?

In the diagonal model above, with a budget of b extra running ticks,
it needs **Ω(n / (b+1))** states for climbs of at most n rises. One
extra tick still requires linearly many states. No fixed number of
states suffices with sublinear slack.

The checker must accept every on-schedule word and reject every word
that cannot fit even with the extra ticks. This bound concerns one-pass
recognition. It says nothing about the number of players an offline
planner inspecting the entire course must keep. A single real-valued
variable can encode infinitely many states.

**How to charge for a mistake.** Make k versions of a section. All
meet on one block at the same rise midway through, then finish with
the same displacement, duration **and velocity**. For any two versions,
swap their tails at the meeting. At least one resulting section is
impossible on schedule, even entering with any speed up to one. Call
that a bad section. Even granting an extra tick the power to excuse
a whole section, each bad section costs at least one. This includes
inserting ground moves between jumps, with every checkpoint still
required. Stone pushes and drag preserve the speed cap of one.

**One more section than the budget.** After a common start, concatenate
b+1 sections. Each can independently be any of the k versions. Suppose
fewer than k states suffice at each meeting.

For each state at each meeting, form a set S of incoming versions. Put
i in S if a path from the start can reach that state using the first
part of version i in this section, with **every earlier section bad**.
Allow those earlier sections to mix the two parts of different versions.
At the first meeting there are no earlier conditions.

Say i in S is safe here if the tail of i avoids a bad section after
every incoming version in S. Each state protects at most one such i.
Two safe versions would allow both ways of swapping their tails, yet
one swap is bad. So at each meeting choose a version safe in no state.
These choices depend only on the checker, since all combinations have
the same meeting places, length and goal.

The word made of the chosen intact versions fits on schedule. Take
an accepting path. At the first meeting its incoming version belongs
to S and is unsafe. Replace the prefix by a path into that very state
that makes the section bad with the original tail. The rest of the path
still accepts. At the next meeting the incoming version again belongs
to S, since every earlier section is now bad. Repeat. Each replacement
preserves the fact that every earlier section is bad, even if it changes
which words made them bad. We end with an accepted word containing
b+1 bad sections, an impossibility.

Thus at least one meeting needs k states. The sections below have
length O(k), so k can be of order n / (b+1).

**Making a repeatable section.** Use the earlier F and α. In one
coordinate write v for speed, v★ = V/√2 for the steady maximum,
u = 2v★/α for cruise speed. A rise at a fraction f of full diagonal
pushes has

    Δx = A v + f D/√2,     v′ = B v + f W/√2,
    Δ(x + A v/(1−B)) = α f.

Start and end each section at an integer center at speed u. From rest,
five rises suffice to reach center 10 at that speed. Use full pushes
to the first checkpoint, one common fraction for three rises and set
the last fraction to restore speed u. Fractions 0.91 and 1 for the
middle three give final coordinates below 9.74 and above 10.31.
Interpolate. Centers 2, 4, 6, 8, 10 fit.

Choose ages d = 2 through k+1. Meet at rise N on center
M = floor(αN) − 3, relative to the section start. As before, at
rise r = N−d go through center p = M−F(d) at coordinate p+R. The
required loss αr − (p+R) is between 2.8 and 4.81. Use a common
fraction from 0.85 to 1 for the first 16 rises, then full pushes.
By the last identity, 0.85 loses over 5.79 blocks and 1 loses less
than 0.23. Interpolation hits p+R exactly.

Follow centers p+F(t) with full pushes until H rises after the
meeting. The velocity deficit at r is at most v★ Bʳ⁻¹⁶, so all later
position deficits against steady travel are at most A v★ Bʳ⁻¹⁶/(1−B).
Conversely any approach to p, even from speed one at section entry,
can exceed the steady displacement from p+R by at most A Bʳ/(1−B).
For N large enough neither error can change any of the relevant
floors. The first disagreement argument now forces a bad section.

At rise N+H the coordinate lies between M+αH−0.81 and M+αH+0.2.
Finish at center M+floor(αH)+35, a distance between 33.8 and 35.81.
Use a common fraction for 15 rises, then restore u on the sixteenth
with f = (u−Bv)√2/W. For incoming speeds between u and v★, fraction
0.85 gives total distance below 33.02 and 1 gives above 38.09.
The last fraction lies between 0.76 and 0.83. Throughout the approach
and finish each gain lies between 2 and 3. To fill in integer centers,
round to nearest and clamp to the intervals reachable from both fixed
ends with increments 2 or 3. Min and max preserve those increment
bounds. Each clamp moves the center no farther than R from the flight
since both endpoints fit and the flight obeys the same increment bounds.

**Why linear section length suffices.** The quadratic irrational α
satisfies |qα−a| ≥ c/q for positive integers q and integers a, for some
c > 0. Square and clear the fixed denominator of α², then divide by
qα+a for the nearest a. Thus the k phases of αd are separated modulo
one by at least c/k. The first L multiples of α leave gaps O(1/L).
Indeed, by pigeonhole find a reduced fraction a/q with q ≤ L and
|qα−a| ≤ 1/L. Then q ≥ cL and the first q multiples are within 1/L
of a permuted grid of spacing 1/q. Taking H a sufficiently large
multiple of k therefore separates every pair of phases by a floor
crossing in F(d+t)−F(d) for some t ≤ H. Since 2R is rational, clearing
its denominator gives distance Ω(1/k) from 2R+αt to any integer for
2 ≤ t ≤ k+1+H. Taking N = 2k plus a sufficiently large constant makes
both exponential errors smaller.

The [exact example](evaluation/bound/test_merges.py) uses 24 versions
of 85 rises, meeting at 108 on rise 46 and finishing at 198. It checks
the rational pushes, every footprint and every pair of splices.
With one extra tick, two sections after the five-rise start suffice.
These 175-rise words meet at (118,118) on rise 51 and (316,316) on
rise 136, then finish at (406,406). At least one of those two meetings
requires **at least 24 states**.

### When waiting cannot recover the lead

On [alternating rises and drops](evaluation/bound/SPARE.md#when-no-amount-of-waiting-helps)
in the disc model, a one-pass checker needs Ω(N) states at one shared
post on rows of N posts **even with unlimited extra time**. Moving just
one earlier post limits the lead a player can carry. A later post
tests that lead. Running can take the player past the edge, but the
lost launch speed costs more than the room still available. Even a
return jump cannot repair the deficit. The [rational examples](evaluation/bound/test_posts.py)
distinguish 143 histories at one post on a row of 1,284 jumps.
The model uses sixteenth-wide posts, a fixed grid and prescribed
flight durations. This is a bound on recognizing rows as they arrive.
It does not force an offline planner to keep 143 players or establish
the same bound for Minecraft.

### Choosing the next landing

How much does the direction of a bend matter? Put a stone at (2,0,0)
and the goal at (2,0,3). Start at rest. Jump with `wrj-123.2810523`
then hold `war4.8699823` for eleven ticks. Compare with
`wrj-56.7189477` then `war-94.8699823`. At tick 11 the two players
are about 0.0000301 blocks apart as they cross the middle of the stone.
On tick 12 they land. Relative to spawn, z is now ±0.10440 and the
velocity along z is ±0.09501. Give both the same second jump,
`wrj27.2882921` then eleven ticks of `war57.3294193`. One finishes at
z = 3.26425. The other misses at z = 2.12112.

In the free disc model we can explain the miss even allowing a different
heading on every tick. The footprint must overlap the goal before move
12 of the second jump. Coasting carries the player 4.70421 times their
incoming velocity on the first eleven moves. From there the second
player needs 2.755 blocks to reach the nearest acceptable point. Even
aligning all pushes gives only 2.646. This assumes an immediate jump,
stone, no clipping, resets or rounding. A run-up changes the calculation.

The [landing search](engine/src/search/legs.rt) uses the same local
calculation on mixed heights, forks and turns. Write t and f for unit
directions at launch and in flight, v for incoming speed and D for the
chord ending one move before landing. Run in direction t before jumping.
For a fixed timing the last move, including its air push, is

    D = A v + L t + R f
    last = B v + K t + S f
         = (B/A) D + (K − B L/A) t + (S − B R/A) f.

With no run, K − B L/A vanishes. The launch push and incoming speed
travel together from the very first move. Compute the exit coefficients
alongside the usual jump radii. In air with drag k, each push adds
exactly its strength times its direction to v + (1−k) p, where p is
position. Sum this through the chord, then add the final push. A ground
move with drag g and push r t prepended to the schedule replaces A,B
by (1+g A, g B) and adds the **new** (A r, B r) to (L, K). The two
[identities](engine/proofs/Shapes.antt) hold over rationals. A test
compares both turns with the disc model tick by tick.

Look up floors within ten blocks on each axis using a grid. Try the
shortest of zero to three running ticks that brings the footprint within
outer reach. Aim for the center, nearest point and a point toward the
goal, trying both bends. Rank by elapsed ticks plus the terrain estimate
at the predicted position and velocity after landing. Simulate the best
proposal, keeping the actual arrival to start another leg. The search
can use an unexpected landing. These samples can miss routes and never
rule any out. The pass spends at most 12,000 steps from the existing
chain budget, charging for each stand indexed, target inspected, turn
queued and tick replayed.

Compared with `3ee3b81` on 320 generated courses, with the same step
limits and any legal route allowed, the biggest gain at 20,000 steps was
on routes that changed direction every three stones. Those went from
46/64 to 64/64. Shorter and longer count common finishes.

| Steps | Finished before → after | Shorter | Longer | Lost |
| ---: | ---: | ---: | ---: | ---: |
| 5,000 | 181 → 221 | 55 | 19 | 0 |
| 20,000 | 289 → 319 | 123 | 21 | 0 |
| 100,000 | 318 → 319 | 125 | 10 | 0 |

**What helped?** In an earlier version scanning all stands, at 20,000
steps, trying only the first run length within reach finished 310
courses against 294 for trying every length, with two target points
and half the chain budget. With the full share, adding the forward
point cost two finishes overall (316 to 314) but shortened 124 of the
313 common finishes and lengthened 21. Zeroing speed just in terrain
scoring with three points and half the budget barely mattered (301
to 302 finishes). Both versions still used the predicted last move
to locate the landing, then carried actual velocity into the next jump.

On 64 longer routes both planners finished all at 100,000 steps. On
the sixteen longest, each with 287 stands, the first finish arrived
within 12,000 steps on one course before and all sixteen after. The
final routes took 10,346 and 9,364 ticks in total. Growth still depends
on the number of nearby stands, turns tried and arrivals kept. Dense
maps can exhaust the queue budget before trying a useful jump.

To reproduce the 320 courses, use Python Random(721) in order by family
(level, mixed, forks, turns, long gaps), then 4, 8, 16 and 32 legs, 16
trials each. From spawn, draw dy by choice([-1,0,1]) except on level
courses where it is zero. The first dx is randint(1,2), then choice([2,3])
on rises or choice([3,4]) otherwise. For long gaps add randint(0,1)
after the first leg. Draw dz by randint(-2,2). For turns swap dx,dz
on alternate groups of three starting with the second group. On forks
place stones at z offsets sample([-3,0,3],3) except at the goal.

For the longer routes use Random(9301), 16 trials each of 16, 32, 64
and 96 legs. Use dx = 2 on the first leg then randint(2,3), draw
dz by randint(-1,1), swap axes every six legs as above, then draw dy
by choice([-1,0,1]). Place stones at offsets (d,−d) in the horizontal
plane for d = −4, 0, 4 except at the goal. Minecraft 26.4.1 matched
both turn traces and the 923 finishes across all four runs on generated
courses (144,125 ticks for the finishes).

On the open set including [skip the ledge](evaluation/challenges/jumps/chain/skip-the-ledge.course),
20,000 steps gave 344/459 finishes against 335. Eleven gained, two lost.
Of the common finishes, 44 got shorter and 17 longer. The old planner
first finished mixed/lc-bonus-5/3 and routes/islands/3 after 18,572
and 19,576 steps. Both came back at a 30,000 limit with the new pass.
At four million the count rose from 434 to 435 with no losses.
On skip the ledge the old planner took 93 ticks at 20,000 and 82 at
four million. The new one found 80 at step 387. On heldout it finished
101/101 at four million, 3.2% over recorded times.

In one paired run at 20,000 steps, alternating which binary went first,
total child CPU seconds including startup went from 1.35 to 1.36 on the
generated set and 4.79 to 4.67 on open. Minecraft also matched all 344
open finishes at that limit, the two recovered routes and the new 84
and 110 tick routes on mixed/lc-bonus-9/1 and mixed/lc-rank-iv/3.

### Let the hard landing use more tries

On [LC Rank III](evaluation/challenges/long/lc-rank-iii/1.course) the
[landing queues](engine/src/search/stages.rt) expanded 852 players at
63 stands before finding a 443-tick route. One stand, (1,10,−16),
took 420 expansions. The terrain map there suggests (0,11,−17).
Another 28 queues expanded three players or fewer. A jump can skip
the suggested target or end up on a different stand.

Keep the successor of each stand from the terrain calculation. A player
in the air stays with the last stand until it finds another support.
Rank stands by estimated time left plus 12 ln(1 + expansions). Within
one queue, look three ticks ahead at constant velocity. Group those
points in half-block squares relative to the next target, separating
grounded players from the rest. Every doubling of offers in a square
adds about two ticks to the price of a new one. This lets another
approach go first. A crowded square still gets turns. The ordinary
search bucket can still merge players. Neither count tells us that
two arrivals have the same continuations.

Run just this pass from spawn on the 69 open chains and six long
courses at 1,300,000 steps, including run-ups, impacts and airborne
decisions. The prototype also tried aiming at its own stand when
there was no path on the terrain map. The integrated pass skips such
starts.

| Order | Finishes out of 75 |
| --- | ---: |
| Both counts | 48 |
| Without counting offers | 43 |
| Without counting expansions | 47 |
| Both counts, stop each stand at 256 expansions | 26 |

Counting offers gained five finishes but lengthened 35 of the 43
common routes. So try this only when the usual guesses find nothing
on a static course. Spend up to 70% of the remaining budget, at most
two million simulated ticks. Each new offer follows at least one
simulated tick, so the queues and shared input trail grow at most
linearly in the tick budget.

Against `a3de44b` at 400,000 steps the full planner went from 14 to
33 finishes on these 75 courses. At four million it went from 30 to
48 on chains and two to three on long. All 32 previous finishes took
the same number of ticks. The new 19 took 3,395 ticks against 2,716
recorded. On the whole open set the count rose from 426 to 446 of 482,
with no loss or change in finish time on common courses.

Equal steps cost different amounts. In one paired run alternating
which binary went first on the 75, both spent about 297 million steps
but total child CPU time rose from 212 to 260 seconds. In another,
with the old planner still at four million and the new one at 2.5
million, it fell from 212 to 176 seconds. The new one then finished
45, gaining 14 and losing one. One common finish got shorter and five
got longer. These timings include startup on a busy machine.

On heldout at four million, chains went from 12 to 18 of 25 and long
from one to two of four. All other courses there finished both times.
Minecraft 26.4.1 matched all 12,497 ticks of the 71 routes the new
planner found across both sets of chains and long courses.

### From landing to landing

The [landing queues](engine/src/search/stages.rt) are the better use of a small
budget. At four million steps they solve 101 of the 104 sections in `chains`,
`long` and their held-out halves, and at forty million the same. There a
second [search](engine/src/search/landings.rt) brings that to 102, and routes
from 3.6% over the best known to 2.2%. It keeps the landings it has reached and
gives whole small searches to jumps between them.

- **Most jumps are cheap, a few are not, and nothing tells them apart.** Of 377
  jumps on known routes, starting just as the route landed, 243 were found
  within 100 steps and 340 within 10,000. The rest took up to a million. Twenty
  thousand steps for each try ran out after a few. Start with 1,500 and double.
- **Count effort by the jump, not by the visit.** Going back one landing and
  starting over with little tried one hopeless jump 36 times.
- **Where a player stands decides the jump.** From the corner of a block, the way
  around the pillar beside it took 44 steps to find. From the middle it took
  22,908. So [sneak to each edge first](engine/src/search/swerve.rt), then
  leave at some angle, hold it for a few ticks and steer home. Leaving at an
  angle and steering home alone took jumps found within 1,000 steps from 298
  to 347 of the 377.
- **A dead end looked cheaper than a wall.** The terrain map charged 2,000 for a
  place with no way on and 100,000 for a way past a wall. Near a neo it then
  aimed for pits. This had misled every search that uses the map.

Tried and left out: stopping at the first way that fails and barring its jumps,
ranking a jump by the whole way through it, up to 40 places from each landing,
and giving this search part of a small budget. With an earlier version of the
queues that made routes shorter, 6.1% over the best known instead of 9.6%, but
solved 82 sections instead of 88.

### An occupied center need not hide the floor

On [Evil XIV](evaluation/challenges/chains/evil-xiv/2.course), replay
tick 71 lands at approximately (−0.01, −1, 15.25). The stone at
(0,−2,15) has a glass pane running up its middle. The player's feet
overlap the stone but miss the pane. Sampling the center erased the
whole landing from the [scene](engine/src/scene.rt).

For a floor rectangle R and horizontal player footprint B, the set
of centers that overlap the floor is R expanded by B. If an overhead
obstacle covers R, expanding both by B preserves containment. Every
center overlapping the floor then also overlaps that obstacle. Test
this separately for each part at the same height. A stack of identical
L-shaped walls covers each part below it, even when no single box
covers the L's bounding rectangle. Checking just that rectangle gave
[LC Rank I](evaluation/challenges/chains/lc-rank-i/2.course) a fictitious
staircase up the inside of the wall at (3,−11) and lost the finish.

This is a cheap test for dropping targets from the map. Several
obstacles together can still cover a retained target. A jump can also
hit a block on the way in. Only simulation establishes a landing.
On [one pane](evaluation/challenges/jumps/shape/pane-rim.course), the
old planner took 31 ticks at four million steps. With the rim present,
5,000 steps suffice to find a 26-tick route.

### How much of a detour is a wall worth?

A blocked line between centers used to outweigh any plausible detour
on the terrain map. That still helps in a maze. On
[Arcade 3](evaluation/challenges/chains/arcade-3/3.course) it sent
the landing queues down to slime at (−16,−8,13) to try for a slab six
blocks higher. On the recorded route, every grounded position was
over five blocks from the slime’s top center on at least one axis.

On a static map with special blocks, after the ordinary landing queues
fail, try a second ranking. Charge 40 for a blocked line and more for
a deep drop or a climb that needs a bounce. Let a proposed link miss
the usual height or gap estimate by up to one block at a premium.
This can point the player toward a useful intermediate landing even
when the proposed jump itself is impossible. Every input still goes
through the same simulator. Charge an estimated 32 steps per stand for
the new map and give the queues at most two million remaining steps.

Starting this retry sooner, at five eighths of the remaining budget,
lost the 443-tick [LC Rank III](evaluation/challenges/long/lc-rank-iii/1.course)
finish at 400,000 steps. Its first route needed 332,087 steps. Leave
the first search its full 70% share.

Of 24 misses on the 75 open chains and long courses at `e8fdea7`, ten
had no first link on the terrain map. Just letting the landing queues
aim back at their own stand solved none of the ten in 1.4 million
steps. With the rim check, the full planner at four million went
from 51 to 60 of 75. The second ranking brought it to 64, including
[LC Rank XIII](evaluation/challenges/chains/lc-rank-xiii/3.course)
where the queues previously could not start. On the original 483
open courses the total went from 447 to 461, before adding the pane
challenge. The extra finish outside chains and long took 60 ticks
on [LC Rank XV](evaluation/challenges/mixed/lc-rank-xv/4.course).

On the same 75 at 400,000 steps the count rose from 34 to 38. The
34 common finishes took nine more ticks in total. At four million,
alternating which binary ran first, total child CPU time including
startup went from 230 to 240 seconds. In a separate run at 3.6 million,
the new planner finished the same 64 in 223 CPU seconds. Timings on
this busy machine are approximate.

Heldout went from 121 to 125 of 130 at four million, all four gains
on chains. Across both sets of chains and long courses, the planner
kept all 71 previous finishes and added 17. Seven common routes were
shorter and five longer, 12,176 ticks down to 12,100 overall. Ten of
the new routes beat the recorded times, though in total the 17 took
3,258 ticks against 3,177 recorded. Minecraft 26.4.1 matched all
15,358 ticks of the 88 routes.

### Where does the player fit?

On [LC Rank VIII](evaluation/challenges/chains/lc-rank-viii/2.course)
the player lands on the lower tread of a stair at (−1,−3,20).
The upper tread starts at z = 20.5. The center of the player must
stay below about 20.2, even though the bottom slab extends to 21.
On tick 193 the center is at 19.938.

For the [retry](engine/src/search/regions.rt), expand each piece
of a floor by half the player's width, then subtract each solid box
at body height expanded by the same amount. Include neighboring cells.
Take the maximal rectangles in the union of what remains. At a corner
two such rectangles can overlap. Either can serve as a long strip to
approach along. Give each its own terrain links and queue, and start
the backwards search at every rectangle of the goal.

This describes static upright clearance on the tops kept by the scene.
It ignores contact tolerances and uses the scene's approximations for
scaffolding, snow, ladders and water. It says nothing about the flight
or where the last horizontal move will take the player. Only the
simulator decides which arrivals to queue.

At four million steps, compared with `7225329`, the planner kept all
462 open finishes and found four more out of 484. It finished
[Arcade 3](evaluation/challenges/chains/arcade-3/1.course) in 194 ticks,
LC Rank VIII in 231, [LC Rank XIII](evaluation/challenges/chains/lc-rank-xiii/1.course)
in 117 and [mixed LC Rank IX](evaluation/challenges/mixed/lc-rank-ix/3.course)
in 45. On [LC Rank X](evaluation/challenges/chains/lc-rank-x/1.course)
it went from 371 to 213 ticks. On tick 190 the player stands on stone
beside a pane at (4,7,−10). Minecraft 26.4.1 matched all 800 ticks of
these five routes. Three other chains got slower by 10, 7 and 2 ticks,
leaving a saving of 139 ticks on the four changed common finishes.
Heldout stayed at 125 of 130. At 400,000 steps the open chains and
long courses stayed at 38 of 75.

Some gains came from the rankings. In this comparison the first queues
on shaped courses spent at most 1.25 million steps. The retry priced
a wall like a few jumps, then favored detours and measured jumps by
the nearest edges of the regions. Keeping both rankings but giving each
stand just its expanded bounding box still found LC Rank VIII and
LC Rank XIII. It missed Arcade 3, mixed LC Rank IX and LC Rank X.

### How much of a route do the landing queues need?

At `7225329` the planner missed eleven of the 75 open chains and long
courses at four million steps. On those eleven, run the landing queues
alone from spawn. The ordinary terrain map gave three finishes at that
budget. Giving the queues just the order of supports from each recorded
route gave nine. At 1.4 million steps the counts were zero and seven.

For that diagnostic, replay the record and note changes of stand on the
ground and while climbing or swimming. Use the ordinary terrain lookup,
trying the horizontal position before the tick too if necessary. Aim at
the next stand. Advance on reaching it or any of the next three, and
otherwise keep the same target. Charge 32 per remaining stand plus the
usual cost for repeated visits. Only the simulated goal counts. The
search had no recorded keys to follow and no prescribed landing points.

At 1.4 million, aiming at the recorded points and rewarding arrivals
close to them still gave seven, with one course traded. Rewarding just
the recorded horizontal velocities gave eight, losing one and gaining
two. All eight combinations of hints about position, speed and time
gave seven or eight each. Minecraft matched the 59 finishes (13,433
ticks). These are measurements with advance knowledge of the course,
including a change in queue order. They say how far the steering can go
with help. Finding the right platforms remains a separate problem.

Even a single intermediate goal sometimes sufficed. Try each distinct
block remembered on an airborne landing before the goal, excluding
spawn. Give the ordinary planner 400,000 steps to reach its top, then
400,000 from its first route's actual end state to finish. Seven of
155 choices worked across four courses. On [Arcade 3](evaluation/challenges/chains/arcade-3/1.course)
the only one was the ladder at (−17,4,−13). Minecraft matched all
1,301 ticks of the seven joined routes.

Across all 173 recorded landings before the goal, including repeats,
starting with the full player state gave 75 finishes in 400,000 steps
each. Zeroing just the horizontal velocity lost eight and gained one.
Reversing it lost ten and gained four. On [Linkcraft](evaluation/challenges/chains/linkcraft-mcpro-io/1.course)
the first landing at tick 19 sufficed and the next at 31 did not.
Reversing the velocities exchanged those results. These altered starts
test sensitivity to velocity. They need not be reachable from spawn.

### Which arrivals count as progress?

On [Linkcraft](evaluation/challenges/chains/linkcraft-mcpro-io/1.course)
the player lands on a wall at tick 19 and a fence at 31. Both times
the horizontal move takes the player beyond the support. Try crediting
the block Minecraft remembers when the footprint misses. With this and
the ladder test below, the ordinary queues finished three of the eleven
misses in 1.4 million steps. They also lost Evil XIV and long LC Rank III
at that budget. We kept the previous rule. A player with no support
underfoot stays in the same queue and can try another approach.

A ladder works the other way round. The feet can overlap the cell
before climbing is possible. On the ordinary map, wait for the center
of the feet to enter the cell. Within it, favor height plus two ticks
of vertical speed. On [LC Rank X](evaluation/challenges/chains/lc-rank-x/1.course)
this reduced the first finish from 419 ticks to 294. Try the
[sneak and jump recovery](evaluation/challenges/jumps/climb/last-grab.course)
when the next move could drop the player below this cell. The split
map also tries nearby ladders as intermediate targets before contact.
Allowing the same recovery on those speculative approaches lost Arcade 3.
For ascents of at least two blocks and steeper than one in three, try
cheaper wall crossings before splitting the floors. These choices only
order the search.

We also tried keeping all queued players, their input trails and the
buckets already expanded when switching between the two unsplit maps.
Charge 40 per block below both endpoints and raise the price of a target
that stays unreached by 12 ln(1 + attempts / 32). Alone against
`7225329` this gained LC Rank XIII and long LC Rank IV at four million
steps. The combined search also finished both. In a paired test of
the climb retry, keeping the queues shortened LC Rank II but lost
LC Bonus 3. Start the retry fresh.

### Combining the changes

Compare with `7225329` on the same courses, using the corner fit,
landing regions, ladder search and backward shortcuts together.
No recorded route or intermediate goal goes into the planner.

| Steps | Courses | Before | After | Ticks on common finishes |
|---:|---|---:|---:|---:|
| 20,000 | Open | 327/484 | 333/484 | 20,577 → 20,493 |
| 400,000 | Open chains and long | 38/75 | 41/75 | 7,240 → 6,827 |
| 4,000,000 | Open chains and long | 64/75 | 71/75 | 11,239 → 10,752 |
| 4,000,000 | Open | 462/484 | 470/484 | 52,132 → 51,187 |
| 4,000,000 | Heldout | 125/130 | 125/130 | 12,433 → 12,056 |

Every previous finish survived in each row. At four million steps,
120 common routes got shorter. Four got longer by 13 ticks in all.
The largest saving was 184 ticks on [Scatter 2](evaluation/challenges/routes/scatter/2.course).
On the new vine challenge, separate from the table, the planner took
25 ticks, down from 30. Minecraft 26.4.1 matched all 596 final routes
and 1,116 random traces (131,703 ticks). It also matched the 42 new
or changed open routes at the smaller budgets and nine such routes
on heldout at 20,000. At this short budget the planner gained three
held-out mazes and lost two pillar courses, from 98 to 99 of 130.

Time the 30 open chains and long courses where the old planner still
had no route after two million steps. At four million, alternating which
binary ran first on one CPU, total child CPU time including startup
went from 112.8 to 115.6 seconds. The planner found seven more routes.
This single run on a busy machine gives only a rough cost.

### Can a jump go around the wall?

On a level stone jump the feet peak about 1.2522 blocks above takeoff
on tick six. The upright player is almost 1.8 blocks tall. So every
position on the free flight contains the same horizontal band, from
1.26 up to standing height above takeoff. Any solid in that band has
to be passed on one side.

On a retry, [project those solids onto columns](engine/src/search/terrain.rt).
Look for a path between the two stands by stepping north, south, east
or west inside their bounding box plus one column on each side.
A post can block the line between centers and still leave a way around.
Looking for an opening separately in each row can switch sides of a
continuous wall. A connected path avoids that mistake. Filling a whole
column for a partial shape, limiting the detour and using the same band
on drops and climbs are guesses. The result only changes the price.

On [long LC Rank II](evaluation/challenges/long/lc-rank-ii/1.course)
the map could still suggest walking onto slime at height 1 and bouncing
to 4.5. A bounce needs a preceding fall. Price a rise above 1.26 from
a floor like a stranded landing. With that change alone the map aimed
for stairs behind a wall. Together the two changes suggested a 26-hop
detour. The queues found a 315-tick route and the planner shortened it
to 302, down from 323 recorded.

Keep each suggested landing optional. Try the corners and edge
midpoints too. In flight, compare where momentum will carry the player
just before the footprint test with how far steering can still reach.
If the landing tick carries the player clear of the support, credit
the block the game remembers on this retry. In the [Linkcraft opening](evaluation/challenges/jumps/chain/past-the-posts.course)
this happens twice in the 46-tick record. The previous planner missed
the shortened course at four million steps. This one takes 63 ticks.
On tick 34 it lands on the wall and moves to z ≈ −4.298. Even the
trailing edge of the footprint at −3.998 is nearly a quarter block
past the wall's edge at −3.75. The next tick starts a jump.

Give just the landing queues 450,000 steps on the 75 open chains and
long courses, excluding map construction. The ordinary queues finished
50. Following the map's suggested order, allowing skips of up to three
stands and charging 32 per remaining stand, finished 44. This also
changes queue priority. Crediting remembered contacts alone gave 55.
With edge aims and the flight estimate that gave 53 on the ordinary
map, 57 looking for openings one row at a time and 61 with connectivity
and the bounce penalty. Those 61 gained 16 over the ordinary queues
and lost five, including long LC Rank III. Keep the ordinary attempt
before the retry.

The full planner charges 96 steps per stand for the new map. Compare
with `359e138` before adding the Linkcraft opening. No recorded inputs
or landing sequence go into the search.

| Steps | Courses | Before | After | Ticks on common finishes |
|---:|---|---:|---:|---:|
| 20,000 | Open | 333/485 | 333/485 | 21,407 → 21,407 |
| 400,000 | Open chains and long | 41/75 | 46/75 | 7,510 → 7,480 |
| 1,400,000 | Open chains and long | 56/75 | 67/75 | 9,890 → 9,888 |
| 4,000,000 | Open | 471/485 | 476/485 | 52,687 → 52,632 |
| 4,000,000 | Heldout | 125/130 | 127/130 | 12,056 → 12,037 |

Every previous finish survived. At four million all 75 open chains and
long courses finished, up from 71. Six open routes got shorter and two
got longer, by 20 ticks on LC Bonus 3 and two on LC Bonus 7. Among open
courses with recorded routes only [LC Rank VIII 4](evaluation/challenges/maps/lc-rank-viii/4.course)
still eluded the planner. Minecraft 26.4.1 matched all 1,049 finishes
in the table, counting repeated routes, and both Linkcraft opening routes.

On the 30 open chains and long courses still unsolved after two million
steps by the old planner, alternate which binary runs first at four
million, with five pairs in parallel. Total child CPU time including
startup went from 130.9 to 128.5 seconds in one run on a busy machine.

### What does the following jump need?

On [Blue Parkour 2](evaluation/challenges/long/blue-parkour-stride-void-26-2/2.course)
the goal lies more than sixty blocks north of spawn. The 562-tick
route starts with five running ticks southwest. Keep the first hop
of the cheapest [terrain](engine/src/search/terrain.rt)
path from each stand. That gives the [landing search](engine/src/search/legs.rt)
a guess at which jump the arrival must set up.

For each of nine points on the landing rectangle try both bends. If
the predicted arrival has position p and velocity v, measure distance d
from p + A v to the next footprint rectangle. A is the carry of
that next jump, up to the move before touchdown. With push radius R,
score d + 8 max(0, d − R). Falling short can cost several running ticks.
Keep the best bend at each of the first two usable timings, allowing up
to six running ticks. Only simulated landings start another jump.

After the quick jump search misses on a long trip, the planner can
spend up to 250,000 steps on this pass. If it fails, pay for it out of
the wider search.
Charging it to the ordinary chain search instead lost maps/lc-bonus-5/2
and routes/pillars/6 at four million steps. They needed 202,341 and
249,131 steps for the first finish.

On the 69 open chains and six long courses, running this pass alone
for 250,000 steps gave 25 finishes. Taking the first bend that hit the
rectangle instead gave 19 and took 400 more ticks on the 18 common
finishes. Ignoring velocity in the score gave 23 finishes, as did trying
only the first usable timing. Ignoring velocity saved 74 ticks across
the 23 courses it still finished. Trying one timing cost 349 ticks on
its 23.

**How far back?** Give each of the nine points an extra cost from the
rest of the terrain path. Estimate the last move to each point by a
straight flight from the preceding center, then price that arrival
against all nine points on the next stand. Subtract the cheapest cost
at each stand and work back from the goal. At the same budget, keeping
these costs or setting them to zero after computing them gave the same
24 finishes. Carrying them back took 83 more ticks in total. The
straight flight forgets the choice of bend. We left this approximation
out. In a second trial we composed carry and push radii for up to eight
immediate jumps. Scoring the largest shortfall to any of those landings
gave 23 finishes. These tests do not settle how far an actual landing
can matter.

Compared with `a3de44b` at four million steps, the full planner went
from 30 to 36 finishes on the 69 open chains, losing none. It still
finished two of six long courses. On Blue Parkour 1 the first route
came at 39,029 steps instead of 216,156. Both searches ended at 556
ticks. On Blue Parkour 2 the route improved from 740 to 562 ticks.

At one million steps on those 75 open courses the total went from
24 to 27 finishes. None were lost, but the common 24 took 57 more
ticks in total. At ten million both planners still finished two of six
long courses. Blue Parkour 2 finished in 562 ticks at step 66,693
instead of 541 at step 764,968. Finding a route early can cost time
on the route.

Across all open courses at four million steps, 426/482 became 432/482
with no losses. The same 114/130 held-out courses finished. Excess
over recorded times fell from 5.0% to 4.4% there. The twelve held-out
chains improved from 15.0% to 9.1%, but the only long finish got worse,
from 3.7% to 13.6%.

Minecraft 26.4.1 matched all 25 routes from the isolated pass and all
38 open chain and long finishes at four million steps (10,988 ticks).

**How much survives the landing queues?** Compare the combined planner
with `63d3922`, which already includes those queues. At four million
steps, both finished the same 51 of 75 open and 20 of 29 held-out
chains and long courses. Twelve routes got shorter and five longer.
The total fell from 12,497 ticks to 12,176. Blue Parkour 2 saved 178
ticks, while LC Rank VI 1 took 35 more. Across the original open and
held-out suites the finish counts stayed at 446/482 and 121/130.
The new rolling rods course adds one more open finish.

On the [sparse sample](#fitting-the-headings-of-a-whole-chain) the
combined planner kept all 444 on-time finishes at 100,000 steps and
all 121 on the longest courses at 200,000. Minecraft matched those
121 long routes, rolling rods and the 71 real-map chain and long
finishes from the combined planner (308,015 ticks).

### What momentum does a known ending need?

On the [two-jump test](engine/src/search/legs/shortcut.rt), a run-up
and two jumps take 25 ticks. Omit the run-up and aim for the old
landing position. Neither bend works with the old second jump.
Landing 0.446 blocks farther west works. The extra 0.0906 blocks per
tick of eastward speed bring the player back within 0.0001 blocks
of the old finish, one tick sooner.

Keep the remaining inputs. In free horizontal motion, the difference
in final position from changing an arrival is Δp + w Δv. Start with
w = 0 at the goal and replace it by 1 + k w going back through a move
with drag k. This is the same [carry](#when-continuous-steering-gives-real-keys)
used to correct small steering errors. Here we can change a whole jump,
including its timing. Aim for p + w v from the old landing. Apply the
same weight to the last move of the new jump and solve the resulting
[two-heading triangle](#choosing-the-next-landing). A sprint with one
turn works the same way.

After the relay, scan backwards on static routes of at least 60 ticks.
Try replacing up to 50 ticks between grounded players. Keep a change
only if simulating the replacement and the remaining inputs reaches the
goal sooner. Continue backwards from the start of the replacement with
its new carry. Clipping, resets, a change of grip or missing a landing
can all spoil the calculation. No test here rules out another approach.

Take the 64 open chain and long routes found by `7225329` at four
million steps, 11,239 ticks in all. Try just this pass on each with
150,000 steps. A fixed weight of three looks ahead about as far as the
[landing queues](#let-the-hard-landing-use-more-tries). Keep zero at
the goal in every case.

| Target at the join | Shorter routes | Ticks saved | Total steps |
|---|---:|---:|---:|
| Position | 33 | 274 | 938,523 |
| Position plus three times velocity | 40 | 361 | 902,268 |
| Carry from the remaining route | 43 | 483 | 683,422 |

In the planner give the pass a tenth of what remains after the relay,
up to 150,000 steps. At four million steps the same 462 of 484 open
courses finished. Of these, 93 got shorter and none longer. The total
fell from 52,132 ticks to 51,303. The 64 chains and long courses saved
441 ticks, including 47 on [LC Rank III](evaluation/challenges/long/lc-rank-iii/1.course).
[Scatter 2](evaluation/challenges/routes/scatter/2.course) alone went
from 439 to 255, still well above the recorded 133.

At 400,000 steps on the 75 open chains and long courses, both planners
finished the same 38. Of those, 24 got shorter and none longer, from
7,240 ticks to 6,846 in total. In one paired run alternating which
binary went first, child CPU time including startup was 49.5 and 49.1
seconds respectively. This was a busy machine.

At four million on heldout, the same 125 of 130 finished, 27 shorter
and none longer. The total went from 12,433 ticks to 12,083. Minecraft
26.4.1 matched the two test routes and all 121 changed open and held-out
routes at four million, including one equal-time change (30,236 ticks).

### Which arrivals share an ending?

The [backward search](engine/src/search/legs/finish.rt) can propose a
retreat, build a pair of jumps from the goal or shorten a known route.
It uses static stone. The other searches can still try different
landings, collisions and timings.

In free horizontal motion with fixed pushes and drag, take the footprint
rectangle R at any future contact. At the start of the ending this
requires p + w v in another rectangle. Start with w = 0. Going back
over a tick with push a and drag k, change w to 1 + k w and translate
the rectangle by −w a using the new weight. On an existing route,
anchor the prediction at the old positions and speeds. Pull back both
the goal and the footprints **before** the horizontal landing moves.
They can be on opposite sides of an edge. Keep the intersection of
these conditions on the same position and velocity.

**Size of one ending.** Each step back multiplies the difference
between two weights by k. Merge the oldest two when the difference
is at most .001. Express both rectangles at the smaller weight,
widening the other by the difference before intersecting. In exact
arithmetic this includes everything both allowed for speeds of at most
one block per tick on each axis. On stone k ≤ .910001, so all weights
at least 99 moves away differ by at most .910001⁹⁹/(1 − .910001) < .001.
At most one new rectangle enters per tick. This bounds the list at
100 independent of the length of the ending. It does not bound the
number of different endings, or the cost of replaying one.

**Joining the ending.** Try a run or a jump with up to six run-up
moves. For two headings u and v, each rectangle asks for A u + B v
in a rectangle after removing the drift from incoming speed. Use
the same three coefficients for both axes. Given a box for u, each
request leaves a box for v. Intersect them, pick a unit vector inside,
then check for a common u. If the guesses fail, split the first box
and try again, up to 16 boxes per timing and turn. This is a search
heuristic. Changes of support, clipping, resets and rounding can all
invalidate the prediction. Replay every proposed join through the goal.
No approximate rectangle removes a player from the main search.

**Do the intermediate contacts pay?** Take the 161 open routes of
at least 60 ticks without shape definitions found by cb4f87f at four
million steps. Give just the new pass 150,000 steps each, starting from
those same inputs. Aiming at the goal alone still checks the new jump's
own landing. The full version also carries the later contacts.

| Constraints from the ending | Shorter routes | Ticks saved | Steps spent |
| --- | ---: | ---: | ---: |
| Final footprint alone | 30 | 84 | 3,270,773 |
| Goal and intervening contacts | 42 | 194 | 2,259,201 |

**Without a route.** At 100,000 steps, plan from each of the 255
[tick 12 landings](#when-landing-farther-forward-costs-a-tick).
The old planner reached the optimum on 177. The new one published
it on all 255 by step 138, then continued looking. All 255 share the
last 15 inputs. These are separate searches. There is no cache across
calls. At 2,000 steps on the 479 moving starts below, running this
before the wall search lost 12 finishes and gained three. The direct fit and
two-jump search now wait for a budget of at least 100,000.

On up to 64 stands the brief search also works back from a straight
second jump, optionally preceded by one or two runs. It gives the
ordinary guess first choice and protects refinement once a route
exists. At 100,000 steps on 300 three-stone turns, 254 finished before
and 259 after. Of the common finishes 28 got shorter, saving 152 ticks,
and none longer. One of the five new finishes is
[drop and turn](evaluation/challenges/jumps/chain/drop-turn.course).
To repeat, place the stones after spawn at (a,h,0) and (a+b,h+k,c).
In order take a from 2 through 5, b from −4 through 4, c from 1
through 5, h and k from −1 through 1. Keep 6 ≤ b²+c² ≤ 27 and
(a+b)²+c² ≥ 17. Use Python Random(322).sample on that list.

**In the planner.** Compared with cb4f87f on its original courses.
At each budget both versions finished the same courses and every
open route was as short or shorter. These are counts at equal step limits.
The cost in CPU time of a step varies. A search can run over the
limit during an expansion.

| Open steps | Finished of 494 | Shorter | Total ticks before | After |
| ---: | ---: | ---: | ---: | ---: |
| 100,000 | 395 | 3 | 33,036 | 33,029 |
| 400,000 | 446 | 28 | 39,871 | 39,799 |
| 4,000,000 | 486 | 38 | 54,744 | 54,565 |

[Scatter 2](evaluation/challenges/routes/scatter/2.course) accounts
for 99 of the 179 ticks saved at four million, from 255 to 156.
The recorded 133 is still faster. Giving the two-jump search its
own time after the guess cost nine ticks on Hairpin 2 at 400,000.
Keeping it within the guess's budget when a route exists restored
the earlier finish.

For moving starts, take the original four-million-step routes with
at least 14 ticks and no shape definitions. Start on each landing
with 5 to 22 ticks left, also taking grounded states 16 ticks from
the end. Use the full state from replay. At 100,000 steps both
finished the same 472 of 479. Five got faster, none slower. The
2,000-step results were unchanged after protecting the wall search.

At four million steps on heldout, the same 127 of 130 finished,
13 shorter and none longer, from 12,347 ticks to 12,331. Minecraft
26.4.1 matched 590 replays (23,568 ticks). These included the 75
distinct changed course and route pairs across the comparisons,
the 255 retreat cases from spawn, all 259 solved turns and the
drop and turn challenge separately.

### Turning once across two jumps

On [two rises](evaluation/challenges/jumps/chain/two-rises.course)
turn just after the first launch. Hold the new direction through
touchdown, a ground step, takeoff and the whole next flight. At tick
20 the center is at (4.755, 3.708) in the horizontal plane. The near
edge of the goal requires z above 3.7 **before** tick 21. Keep the
first 11 inputs but aim the remaining run and jump from the middle
stone's center toward the goal's center. Use war8.130102, wrj-36.869896,
war8.130102, then hold. At tick 20 z is only 3.548. The player hits
the side on tick 21. The winning 21 ticks leave a gap of two to the
turn lower bound.

**A family of endings in one coefficient.** In free motion let the
straight second jump with unit heading u carry (p,v) to
(p + C v + A u, D v + B u). Every later test of position plus w
times velocity now asks for

    p + (C + w D) v + (A + w B) u in R.

Carry one extra scalar per rectangle. The landing itself gets a
separate test one move earlier. Share u with the last part of the
approach and add the two coefficients of u. The [same two-heading
fit](engine/src/search/legs/finish.rt) now searches over the direction
of the ending too. There is no loop over sampled final angles. It
still tries different timings, turn ticks and intermediate stones,
and splitting the heading box has a budget. This gives no bound on
how many different contact schedules matter.

**Eliminate a whole set of turn ticks.** For a given timing, changing
the turn tick reassigns nonnegative contributions between headings.
At each gate, after removing the drift, the condition is a x + b u
in a rectangle with x and u unit vectors. The sum a + b is independent
of the turn tick. If even the nearest point is farther than this sum,
one test rejects all splits for this timing. This argument uses exact
free motion. As with the rest of the fit, it only filters proposals.
Replay decides whether any of them works.

Take the 161 open routes of at least 60 ticks without shape definitions
returned by b955b39 at four million. Start each experiment from those
inputs and allow 150,000 steps per course for the backward fit alone.
The second sweep can change the last jump before each join and keep
the inputs after it.

| Sweeps | Shorter | Ticks saved | Steps testing splits separately | Steps with shared reach test |
| --- | ---: | ---: | ---: | ---: |
| Fixed ending | 16 | 44 | 2,265,937 | 1,773,864 |
| Change the last jump | 13 | 19 | 2,010,099 | 1,309,549 |
| Fixed, then change the last jump | 21 | 58 | 3,614,636 | 2,572,691 |

Each row returned identical inputs with and without the shared test.
The 28.8% saving in the last row concerns these sweeps alone. The
second sweep adds work to the first.

**In the planner.** Give all nearby stones a chance with the original
fixed heading before trying the new family. Interleaving the two
attempts at each stone made two of the 300 turns longer at 100,000
steps in an early trial. With the separate passes and the shared test
the planner finished 260 instead of 259, shortening 15 common finishes
by 23 ticks in total. On the 255 retreat starts it still reached every
optimum, now by step 137.

Routes of 12 through 59 ticks now also get up to 2,000 steps from the
remaining budget for shortening, including the older shortcut pass.
Some gains on short routes and shaped blocks come from this change.
Compare against b955b39 on the original 495 open courses. Both versions
finished exactly the same courses at each limit, none slower in ticks.

| Steps | Finished | Shorter | Total ticks before | After |
| ---: | ---: | ---: | ---: | ---: |
| 100,000 | 396 | 3 | 33,053 | 33,049 |
| 400,000 | 447 | 38 | 39,823 | 39,736 |
| 4,000,000 | 487 | 19 | 54,589 | 54,554 |

On heldout at four million the same 127 of 130 finished, 12 shorter
and none longer, from 12,331 ticks to 12,312. Repeat the moving start
test above on b955b39's routes at 100,000 steps. The same 480 of 487
finished, 21 shorter and none longer. Minecraft 26.4.1 matched 624
replays (25,711 ticks), counting the 84 changed routes across budgets
and heldout, 25 changed moving starts with their original approaches,
the 255 retreats and all 260 solved turns.

**Other ways to reduce the number of endings.** In the one-axis
schedule model, a collection of cheaper polygons can replace a new
one if their union covers it. Each arrival may choose its own witness.
Pulling a union through a move distributes over the members. Testing
this by subtracting convex pieces left up to 141 pre-landing labels
on the eight two-height rows above. A separate trial clipped each
polygon to a convex outer bound on arrivals propagated forward from
spawn, leaving up to 160. Both counts improved on 187, with substantial
extra work and no uniform bound. Neither experiment is in the planner.

### The cost of losing speed

On [stair reversal](evaluation/challenges/jumps/basic/stair-reversal.course)
run for one tick, then jump three times to finish in 28. Move the goal
[one block west](evaluation/challenges/jumps/basic/stair-reversal-short.course)
and 27 works. Minecraft 26.4.1 matched both. Why is making the earlier
turn so hard? Try jumps on ticks 1, 10 and 19 in the free horizontal
model of the [steering check](engine/BOUNDS.md#how-much-steering-is-left).
Before the second and third landings we need

    8 z₁₇ + x₂₆ − 4 z₂₆ ≥ 25.59987.

Give the player a free speed reset after tick 17 and **all three**
landings fit. Use (0.3,0.9) of the push through tick 8, (0.6,0.8)
through tick 17, then (0.6,−0.8). The reset discards 0.278 blocks
per tick. With the 0.003 speed limit on resets, the score is at most
24.478 if any reset occurs before the last move, or 25.500 without
one. The [test](evaluation/bound/test_steering.py) checks the witness
and the two bounds. This excludes one schedule under the projection.
Other contacts can brake much harder, as on the chest turn.

**A common allowance for all steering.** Pull a score on checkpoint
positions back to a price qᵢ on each push, assuming no resets. A push
of radius r earns at most w = r |q|. The free cap is the sum of w.
For a normalized control u and preferred heading d = q/|q|,

    loss = w (1 − d · u) ≥ (w/2) |u − d|².

Zero prices impose no restriction. Without resets, the sum of losses
cannot exceed the free cap minus the demand. This limits individual
push angles too. A reset after tick i adds qᵢ₊₁ · v to loss, where v
is the velocity discarded. It can be negative. Even tiny resets cannot
just be ignored.

**Carry one quadratic lower bound.** Track velocity s of the preferred
trajectory, and a number A such that loss so far is at least A |v − s|².
Combining that with the cost a = |q|/(2r) per squared unit of push error
and applying drag k replaces A by A a / ((A + a) k²). Use a/k² on the
first tick from rest, and keep zero once A vanishes. Now, after drag
and before the possible reset, if |v| ≤ δ then the loss after resetting
is at least

    C = A |s|² − δ |qᵢ₊₁ − 2 A s|.

Expand the square and drop A |v|². To cover both choices next tick,
lower A to C/|s|² when s is nonzero. If C is negative, charge −C
against the cap and use zero in place of C. When s is zero the reset
leaves no error. For each possible **last** reset, subtract C from
the free cap plus allowances so far. No later push can recover more.
This covers every reset history without enumerating any.

The [checker](evaluation/bound/steering.py) rounds price lengths up,
preferred directions towards zero and A down. For rounded length L
and direction d it charges r |q − L d| to the allowance. The three
[AnTT lemmas](engine/proofs/Shapes.antt) cover the steering inequality,
combining quadratic costs and discarding velocity. The Python pass and
its link to the game are outside those proofs.

**How often does this help?** On the 384 three-rise layouts above,
the check excluded 94 immediate schedules, the same count as the
earlier solver. Of the rest, 56 could not use a reset and eight needed
all three launch directions within 30° of their respective optima.

On 3,000 other rising schedules, the free cap fell short on 1,172.
The reset check retained 1,106 exclusions immediately and all 1,172
after varying one weight. A nearly unpriced push can ruin the velocity
bound. Paying a little more in free reach can restore it. On 480 fresh
schedules mixing heights and turns, 146 fell short without resets,
128 were excluded immediately and 140 after varying weights. The six
others remain open. None of these counts measures planner solves.

To reproduce the climbs, use Python Random(529), 500 trials each of
2 through 7 rises. Draw the first x,z by randint(1,2), randint(0,2),
then add randint(1,4), randint(−3,3) each rise. For mixed heights use
Random(9207), 120 trials each of 3, 5, 7 and 9 jumps. Each time draw
dy by choice([-1,0,1]), dx by randint(1,2) on the first jump then
randint(2,4), dz by randint(−3,3). Swap dx,dz on alternate pairs
starting with the second pair. Allow 14, 12 or 9 moves for a drop,
level jump or rise. In both samples check overlap one move before
each landing and jump again immediately.

## What cuts the search

Measured with the set search on 337 open courses of every kind, without
sneaking. The score is the longest time it can rule out, as a share of the best
known route.

- **A better time left is worth more than a faster search.** A hundred times
  the work took the score from 74% to 84%. Take away the estimate of time left
  and it falls from 78% to 35%.
- **The clock is accurate enough, but not safe.** On the 172 courses where it
  can be compared, it scored 96% against 83% for the distance map, for the same
  work on sets. Real maps went from 67% to 94%. Each course had just enough
  slack that the clock never ruled out its best known route, 2.5 ticks on
  average. That slack came from knowing the route, and building the clock was
  not counted.
- **Judge a time left by the routes it wrongly rules out.** With one tick of
  slack for all, the clock seemed to close 201 courses. On most of them it had
  cut off the best known route.
- **Straight-line time was never too late** on any tick of the 337 routes, but
  it falls short by 18% of the route on average. The distance map falls short
  by 17% and is sometimes a tick too late.
- **Open floor hardly occurs.** No standing set had seven blocks of level floor
  around it, and one in 25 had a single block. Proving that few jump timings
  matter on open floor would cut almost nothing.
- **Dropping covered sets matters little here.** Without it the score falls
  from 78% to 76%. More than half of the sets kept come from walls, edges and
  missed landings met in the air.

## The soonest anyone could arrive

[BOUNDS.md](engine/BOUNDS.md) explains how `./stride bound` works. With
600,000 moves for each course, about half a minute, it proved 115 of 435 records
to be the best there is, under the assumptions stated there. It declines 69
courses. On the rest, the bound averages 96% of the best known time on jumps,
84% on routes, 71% on real maps and 32% on terrain. No bound went over a
recorded route.

- **Bounds and searches point at each other's mistakes.** `lip-bump` had a bound
  of 8 and a record of 15. The gap was in the search, which never tried to duck.
- **Fill the course instead of following routes.** Wrapping everyone in one cell
  into one shape makes the work grow with the size of the course and not with
  the number of routes. The first version kept the past of each shape and needed
  a solver. It finished 62 of 366 courses in ten million steps.
- **Forgetting the past costs nothing if the shape says the right things.** A
  shape that knows the most of `place + s * speed`, for a few `s`, moves by a
  formula. One tick turns each such sum into the next, and the sum with `s`
  near 7 is where a jump lands. Sums with `s` below zero say where a player
  came from, which cut the number of moves by about a third. Six values of `s`
  did as well as 13.
- **Rough first, then only where it is undecided.** Steps counted back from the
  goal in a map of four-block cells tell a finer map what to skip. One neo goes
  from 22 ticks to its true 25 that way in a tenth of a second.
- **Cut places finely and speeds hardly at all.** Four ways to be going did as
  well as cells of 0.1 blocks per tick, for a fraction of the work.
- **Runners creep, flights do not.** Each tick on the ground lets a player drift
  to the far side of its cell. Cells on the ground want to be half as wide as in
  the air. Cutting flights by where they began and would end instead of where
  they are gained nothing.
- **Give shapes no room to spare.** Padding them by 0.02 blocks, meant to save
  work, loosened a map from 88 ticks to 68 and made more work.
- **Think in rooms, not walls.** Splitting a move on the sides of each wall made
  hundreds of overlapping pieces. Whatever a player runs into, it ends in some
  largest empty rectangle, or at a side of one.
- **Being held back at an edge is one shape.** Such a player ends between where
  it was and where it wanted to be, with its speed. Unless something hangs
  overhead, crouching for it gives no choice that a standing player lacks.
- **Test one tick at a time.** Shapes that wrap many players are roomy enough to
  hide a missing rule. Whole maps lost nobody even with walls left out. Wrapping
  a single player afresh on every tick lost 172 of 2,000 instead, and turned up
  most of the quirks above.
- **Rare players need many tries.** After a million clean ticks, the next few
  million still lost five players in three ways: two hanging past an edge who
  stepped straight back, one leaning on a wall too gently to notice while another
  wall stopped it, and two who crouched under a block during a long fall. An early
  bound of 77 on one course was really 67. The missing rules had made it look
  better.
- **Keep every way out.** A cell sends players on many times. Dropping the ways
  that came too late the last time made the count back from the goal too high.
- **Touching is not standing.** A shape sliding along a wall can meet the goal
  block with no overlap at all. Compare such limits exactly.
- **Keep orthogonal correlation at walls, and propagate `s`-convexity.** When a
  wall fixes one axis (`hold`/`unhold`), the other axis's `place + s * speed`
  still gives exact diagonal bounds, and `settle` can tighten intermediate `s`
  levels by chords. Together these lifted `ebb` on 102 routes from 89.0% to 89.8%
  at the start (93.8% to 94.5% mean, 0 overestimates).
- **Intersect forward and backward tubes.** Running a corridor-only forward
  `Span` pass in `Ebb::whole` (after a backward hop count from the goal) and
  intersecting forward and backward `Span`s in both `ebb` and `limit` (proved
  sound in [Shapes.antt](engine/proofs/Shapes.antt)) took `ebb` on 102 routes to
  92.9% start / 96.4% mean and `bound --moves 600000` from 97 to 128 proven (76%
  to 79%). Running that forward pass inside the planner's `Ebb::new` starved the
  10M search budget, so it stays off there.
- **Refine only the rooms on the earliest spurious witness.** Starting `limit` at
  one cell per room (no speed split), breaking each pass as soon as the goal is
  touched, and subdividing only rooms on the traced parent chain took `bound
  --moves 600000` to 133 of 435 proven (81%) and held-out bounds from 6 to 21 of
  101 proven (80% to 91%), with 0 lost across 17,800 random players (1.6M ticks).
  Targeted velocity splitting from Farkas/IIS witnesses gave no further gain
  (still 134 / 81%) because single air rooms at fine splits still blew the 600k
  budget, so it was removed.
- **Solid walls are not ceilings, and interior seams are not edges.** Checking for
  air beneath a ceiling in [way.rt](engine/src/search/way.rt), skipping floor
  seams covered by adjacent floor via `empty` in [ways.rt](engine/src/ways.rt),
  and falling back to a sound 1D horizontal upper-envelope plus pure-gravity
  floor in [limit.rt](engine/src/search/limit.rt) when `Ebb::whole` runs out of
  room lifted `bound --moves 600000` from 81% to 89% (terrain 11% to 70%, maps
  65% to 76%, mixed 58% to 71%) while cutting CPU 17%.
- **Squeeze the forward–backward horizon `L`, and do not wrap across ticks.**
  Because `Ebb::whole(L)` intersects each backward tick `t` with forward states
  up to `L - t`, a loose horizon `L` bloats `F(L - t) ∩ B(t)` and lets backward
  wrapping drop below what the forward pass already ruled out. Keeping the
  partial lower bound from `flow`, `forward_spans`, and partial `undo`
  (`Ebb::lower` and `Lack::Room(partial)`), binary-searching tighter horizons
  `L < last` (and switching directly to the `last - 1` tube when `soonest ==
  last - 1`, which excludes any real `last`-tick route), and keeping `fill`
  strictly tick-layered without cross-tick wrapping or `CREEP` padding took
  `bound --moves 600000` to 142 of 443 proven (92%; maps 85%, mixed 80%, terrain
  73%, jumps/diagonal 98% with 2 proven, jumps/chain and jumps/momentum 100%)
  and 24 of 101 proven (94%) on held-out courses, while cutting bound CPU 19%,
  with 0 lost across 23,750 random players (2.56M ticks). Splitting grounded
  velocity magnitude at fine levels (0.25 / 0.125) gave no further gain (+7%
  CPU, same 140/92%) and was removed.
- **Keep diagonal and `s`-level correlation across sneaking edge-holds, use 32
  headings with an $O(N)$ cyclic stack, and fall back to coarse-way octagon
  reachability on giant worlds.** Previously `Fan::between` in
  [span.rt](engine/src/span.rt) collapsed `held`/`unheld` onto an axis-aligned
  bounding box (`around(ends)`) and wiped `sums[k]` to `FAR`, giving up to a
  +41% diagonal teleport whenever a platform edge was present; replacing it with
  the exact dual step `p' = p₁ - λ w = p₀ + (1 - λ) w` plus the outward rim
  direction `Held.dir` in [ways.rt](engine/src/ways.rt) lifted `jumps/diagonal`
  from 2 to 9 proven immediately. Raising `TURNS` from 16 to 32 (4× lower
  polygon corner overshoot, +1.96% to +0.48%) with an $O(N)$ positive-combination
  cyclic-stack `tighten()` (exact on bounded 32-gons, 27% faster than 105-pair
  SIMD corners) lifted `jumps` + `routes` to 166 proven (98%; `jumps/diagonal`
  11/16 at 99% with 10 proved in 0 moves, `jumps/neo` 21/28, `routes/steps` and
  `routes/trap` 6/6 at 100%). On giant worlds where `Ebb::whole` exhausts budget
  in `flow`, a coarse-way octagon `flow` fallback (`coarse_ways` +
  `Ebb::coarse_lower` in [ebb.rt](engine/src/search/ebb.rt), merging wall-stops
  and edge rims into one bounding `Way` per target stage) lifted `terrain` from
  73% to 79% (`natural-64` up 30–52 ticks/course), `maps` from 85% to 87%, and
  `mixed` from 80% to 82%. Overall `bound --moves 600000` reached 173 of 445
  proven (94%) and held-out bounds reached 39 of 101 proven (96%, 6.5× the
  initial 6), with 0 lost across 23,850 players (2.57M ticks). Fixed multi-pass
  subsets of `(j, k)` corner pairs in `tighten()` left up to 1.0+ block errors
  on wide gaps and were discarded in favor of the exact cyclic stack.

### Following the first arrival

[Following individual histories](engine/BOUNDS.md#try-the-first-arrival)
from the lower bound found two faster routes on the first steering attempt.
Both match the resulting bounds under the general map's assumptions. The
ordinary planner still took 17 and 122 ticks with a 12 million step limit.
The saved routes simplify what the solver found.

- On the [oak stairs](evaluation/challenges/jumps/shape/stairs.course),
  start jumping on tick 5 and jump every other tick. Look straight ahead
  except on tick 13. At 30° the next riser stops forward motion at
  z = 5.7. At 31° the player stops short of it at 5.69886, keeps 0.34728
  forward speed and finishes in 16. Every integer angle from 31° through
  72° works. At 73° the player ends at z = 6.69976, short of the goal.
- In the [hole tunnel](evaluation/challenges/jumps/technique/tunnel-60.course)
  the map admitted 120. The search excluded that time and replayed 121,
  jumping on exactly the same 44 ticks as the old record. It suffices to
  change the old view on tick 99 from −135° to 0° and restore it on 100.
  At 12° the player passes z = 56.3 on tick 114 and misses the floor.
  At 11° the player reaches 56.29945 and stays in rhythm. Integer angles
  down through −19° win. At −20° the player finishes short at 59.69912.
  Minecraft 26.4.1 matched the stair sweep from 0° to 90° and the tunnel
  sweep from −135° to 45°.

Each recorded, listed course got one thread, 100,000 moves and a horizon
of the previous record. `--pursue 200000` also allowed 200,000 planner
steps for steering. The table counts courses where following histories
raised the initial map bound, produced a route, or gave a stronger or
weaker lower bound than ordinary `bound --moves 100000`. The two methods
spend their map budgets differently. No lower bound exceeded a record.

| Set | Courses | Raised map bound | Simulated routes | Stronger | Weaker |
| --- | ---: | ---: | ---: | ---: | ---: |
| Jumps | 175 | 20 | 92 | 2 | 19 |
| Routes | 102 | 33 | 23 | 15 | 38 |
| Maps | 51 | 7 | 2 | 11 | 27 |
| Held out | 105 | 42 | 17 | 11 | 32 |

Minecraft matched all 5,372 ticks of the 134 generated routes. On 14
courses the search both raised the map bound and reached it. On 71 it
tried steering without finding a route. On the other 228 the search
never got as far as steering within the budget. On jumps,
turning off reuse of excluded shapes in the prototype cut routes from
92 to 86 and weakened five bounds. In the tunnel it took 19,381 moves
in place of 8,400.

On real maps only [CCPK Gray 1](evaluation/challenges/maps/ccpk-gray/1.course)
and [Parkour Spiral 2](evaluation/challenges/maps/parkour-spiral/2.course)
gave routes, matching 91 and 46 ticks. The map itself ran out on 24 of
51 sections. On [LC Rank VIII 4](evaluation/challenges/maps/lc-rank-viii/4.course)
even a million moves with a 40-tick horizon ran out at 33 without getting
to try any keys. On [the preceding section](evaluation/challenges/maps/lc-rank-viii/3.course)
300,000 moves and four million steering steps left 39 open after 888
unsuccessful fits. This is why the method is optional.

### One price per block

On a [branching climb](evaluation/bound/test_contacts.py) with 515 stones,
one [potential](engine/BOUNDS.md#one-potential-for-every-ground-contact)
rules out every finish before tick 2,840 under the stone projection.
It takes 516 integers and 3,074 edge inequalities, including the ways
back down. It needs no choice of route, jump times or contacts.

Start at the origin. Price a return to the start at 1, (3,1,0) at 10
and (7,0,0) at 24. From rest the first eight moves of a jump cover at
most 1.901 blocks, short of the 2.199 needed for the first rise. From
there a walk off the edge can reach a block one lower only up to 3.586
blocks away between centers. The next gap is four.

Repeat the following group 64 times. From (x,y,0) at price t, put the
next stones at these offsets, adding the indicated prices to t.

| X | Y | Z | Price increase |
| ---: | ---: | ---: | ---: |
| 4 | 1 | ±1 | 9 |
| 4 | 0 | 0 | 12 |
| 8 | 1 | ±1 | 21 |
| 8 | 0 | 0 | 23 |
| 12 | 0 | 0 | 35 |
| 15 | 1 | 0 | 44 |

Take the last stone as the next origin. Rising first and staying high
costs 9 + 12 ticks to the second fork. Taking the lower middle stone
first and rising next costs 12 + 9. Either can drop in 14 and rise in
9 more. Just these alternatives give 2⁶⁴ jump schedules in the graph.
The inequalities also check all possible skips. The last price is
24 + 64 × 44. The general `bound` at 600,000 moves stopped at 2,837.

Minecraft 26.4.1 matched 192 distinct schedules to the last bit, 545,280
ticks in all. In [the generator](evaluation/bound/test_contacts.py) use
all late rises, all early, both alternating orders starting with late
then early, then 60 lists from Python `Random(312).choices((0,1), k=64)`
on one stream and 128 more with seed 5544. Alternate sides +1 and −1
between routes. The other schedules are untested.

On recorded static stone courses the same check matched 20/154 jumps
and 2/102 routes. Both 153-tick branching staircases closed. It matched
none of 68 maps or 101 held-out routes. No bound
exceeded the record. Across 5,264 grounded ticks of those 425 replays
each prefix had a walk through the graph consistent with its grounded
positions and elapsed times. A wide floor exposes the weakness. Every
new block lets the projected player start at its far edge at full speed.
Forgetting the landing position costs little when the next gap forces
a whole flight, and can cost almost every running tick otherwise.

### How far can a run-up go?

On a level stone bank with no ceiling, two numbers suffice for a
run-up of **any length**. After a ground step bound the last move by
0.421. After a jump landing bound it by 0.319. Both bounds are on
Euclidean length. The larger overhang goes with ground
drag, so it leaves less momentum. Taking the larger of both overhangs
and both speeds independently loses the result.

This is conditional on the [stone contact projection](engine/BOUNDS.md#carry-momentum-between-contacts).
The [integer check](evaluation/bound/test_momentum.py) advances each
of those caps through a ground step and a twelve-tick jump. Neither
exceeds the corresponding cap. Spawn is slower. Repeating the calculation
to the next support gives the following limits, with both 0.801 footprint
allowances included along an axis.

| Last arrival | Rise one | Level | Drop one |
| --- | ---: | ---: | ---: |
| Step | 4.827704 | 5.755116 | 6.365347 |
| Jump | 4.963273 | 5.937365 | 6.572134 |

The numbers are center separations. A walk off to the lower bank gives
less reach. For a diagonal compare the Euclidean distance between the
footprint boxes with the corresponding entry minus 1.602. This rules out
[up four](evaluation/challenges/jumps/height/up-1-gap-4.course),
[level five](evaluation/challenges/jumps/linear/gap-5.course),
[down six](evaluation/challenges/jumps/height/down-1-gap-6.course)
and the [4×4 diagonal](evaluation/challenges/jumps/diagonal/4x4.course)
regardless of the approach. Each has only two banks. On mixed ground
the caps have to follow the possible contacts. A short flight under a
ceiling, for instance, can leave more speed.

### One turn closes 33 crossings

On a [205-rise stone climb](evaluation/bound/test_rises.py), **1,847
ticks** suffice and no faster play survives the [check against the
stone tick](engine/BOUNDS.md#a-platform-price-checked-two-rises-at-a-time).
The certificate assigns an extra two ticks to every block with negative
Z and zero to every other block. Add nine per level. The verifier needs
646 digits and checks at most three successive layers together. It reads
neither the replay nor any list of itineraries.

The player can start up the positive side immediately. On the other side
the first stone is at (2,1,−3). It needs over 2.504 blocks of horizontal
travel before landing. Even with a running tick the first jump gives at
most 2.310373. The winning route takes two runs into that jump, turns
east and spends most of the climb coasting between launches.

Why not start immediately and cross later? Every sixth rise from 12
through 204 has a bridge. To cross on schedule, one jump goes four
blocks back along X and the next four forward. Meanwhile the player
must cover at least six along Z between stone centers. Each jump fits
the distance test on its own. Just taking the last bridge, the positive
side offers two disjoint landing boxes at each of levels 2…202. Every
one of those 2²⁰¹ sequences passes the independent gap tests.

For consecutive landing blocks A, B and C, the crossing needs

    |Ax − 3 Bx + 2 Cx| + |Az − Cz| ≥ 18.

Even with arbitrary edge holds and side stops, the upper limits are
16.859 without a run, 17.037 with one on the first leg and 17.552 with
one on the second. A run anywhere else leaves the first limit in force.
A player arriving at a bridge from the negative side has already paid
the two ticks. This is why the certificate can forget the approach
after checking a turn.

The old block graph and speed curves both give 1,779 under their broader
ceiling assumptions. With the new clearance check, independent gaps give
1,845. Adding the turn but allowing 0.395 speed at every checkpoint gives
1,846. Bounding checkpoint speed by 0.3051 gives 1,847. Moving just the
first bridge one block forward breaks the certificate. That alone says
nothing about whether a faster play exists there.

Minecraft 26.4.1 matched all 32,439 ticks of 33 winning routes on the
family from 13 to 205 rises in steps of six. The
[19-rise course](evaluation/challenges/jumps/chain/two-crossings.course)
is a challenge. The lower bound combines proved movement contracts,
executable checks and a written argument. The checker covers
clear stone climbs and stops two ticks above the vertical minimum.
At four million steps the unmodified planner found 1,848 on the longest
one. The general bound stopped at 1,443 with a budget of 600,000 moves
and two threads.

### Paying for a change of direction

One [score calculation](evaluation/bound/chords.py) covers runs, jumps
and drops in any order. Even allowing either horizontal component to
stop against an imaginary wall or hold at an imaginary edge on every
move, the [weave](evaluation/challenges/jumps/basic/stair-weave.course)
requires

    3 z₈ − 2 z₁₇ + 2 x₂₆ + z₂₆ ≥ 18.592.

The upper bound is less than 18.421. Dropping any checkpoint still
admits the [earlier witnesses](#three-landings-can-disagree-even-when-every-pair-works).
Checking all earlier schedules and replaying the recorded route
gives 28 ticks under the projection. Free holds still leave the
[two-rise turn](evaluation/challenges/jumps/basic/stair-turn.course)
at 18. The specialized bound charges the weaker launch after sneak.

A tempting shortcut prices positive and negative speed separately and
pays each push the larger of the two prices. It can count a velocity
that has already been discarded. Give three moves unit pushes and unit
drag on one axis. Pay 2, −2, 1 for their respective displacements.
The separate prices give 3 + 2 + 1. The first push would have to survive
until move three while the second travels the other way. The actual
maximum with free holds and stops is 5. The
[backward calculation](engine/BOUNDS.md#a-turn-with-any-number-of-checkpoints)
keeps both alternatives whenever the two prices conflict.

On [skip-the-ledge](evaluation/challenges/jumps/chain/skip-the-ledge.course)
the old graph gives 57 ticks. Keeping the last move raises it to 80.
On [up-down](evaluation/challenges/jumps/chain/up-down.course) the
bounds are 34, 40 and 47 with the schedule check. Both final answers
match the replay. On the weave and
[this turn](evaluation/challenges/jumps/basic/turn.course) pricing
individual checkpoints alone leaves a tick open. On up-down, pricing
distances through several consecutive contacts already suffices.

For each recorded static stone course in these sets, compare the old
contact graph, the new curves and the curves with `--turns`. Each column
gives the number matching the recorded time and the mean ratio of the
bound to that time. These are offline bounds under the same vertical
assumptions. The curves also use the disc bound on overhang and the last
column assumes the component rules above. The planner is unchanged.

| Set | Courses | One price | Curves | With turns |
| --- | ---: | ---: | ---: | ---: |
| Jumps | 157 | 21 / 53.3% | 25 / 59.7% | 49 / 79.5% |
| Routes | 102 | 2 / 55.1% | 5 / 64.4% | 16 / 75.7% |
| Held-out routing | 101 | 0 / 57.0% | 5 / 67.4% | 15 / 78.1% |

No bound exceeded the record. In Stride replays, each of 4,294 grounded
ticks over 22,622 moves admitted a consistent chain of supports, last
moves and speed limits. These replays used the Stride simulator. Median CPU time to build and check the
curves was 7, 6 and 3 ms respectively, rising to 78, 160 and 163 ms with
turns. These are separate Python costs. A dense maze can take seconds
just to propagate the curves.

### How far along the bank can the fast arrivals be?

At a landing, bound **where** the player can be at each speed. Keep eight
position limits, along the axes and diagonals. A fast landing near the
back of a bank need not cover a slower one near the front. Intersect with
the bank before the landing move, add the move, and keep both if neither
covers the other. [The check](engine/BOUNDS.md#where-can-a-player-with-that-speed-be)
uses every possible next contact, including a return, a step across a gap,
a launch retry or a ceiling hit. It grants any loss of speed or travel
on a side impact. It can turn the remaining speed for free.

On [64 banks](evaluation/bound/test_windows.py), 1,424 blocks from spawn
to goal, the lower bound and replay meet at **4,081 ticks**. Each section
adds 22 blocks. From the previous stone the bank occupies offsets 5…12,
then there are single stones at 17 and 22. A two-high pillar stands four
blocks to the side at offset 3. The replay touches just three places on
each bank, leaving from beyond its far edge. It runs four ticks before
the first bank and three before every later one. At 1, 2, 4, 8, 16, 32
and 64 sections the lower bound is 49 plus 63 per section. Moving all
pillars one block closer lowers the four-section bound from 301 to 294.
That does not establish a faster route.

On the longest course the earlier momentum curves give 2,589, or 2,601
with the default history budget. Remove the pillars and the new check
still gives 4,081. On that flat version, replacing each landing window
with the entire supporting square expanded by the last move gives 2,589.
Keeping the windows but restoring 0.395 speed at every contact gives
3,248. Even restoring only 0.230 after a run and 0.291 after a jump
gives 4,013. Both are upper bounds by the [flat bank calculation](#how-far-can-a-run-up-go).
Three runs buy distance at the cost of a slower next jump.

On the 145 recorded single-level full stone courses, compare the earlier
curves with `--turns` and the new windows with the default horizon. Entries
are matches to the record and mean bound divided by record.

| Set | Courses | Curves with turns | Windows |
| --- | ---: | ---: | ---: |
| Jumps | 48 | 25 / 87.8% | 36 / 99.1% |
| Routes | 49 | 11 / 85.5% | 18 / 97.4% |
| Held-out routing | 48 | 13 / 90.1% | 21 / 97.6% |

Windows raised 75 bounds and lowered 19. None exceeded the record.
On [this turn](evaluation/challenges/jumps/basic/turn.course) directional
pricing still wins 26 to 25. Where both sets of assumptions hold, take
the larger bound. That matches 83 records out of 145 (39 jumps, 20
routes and 24 held-out), compared with 75 for windows alone and 49
for curves with turns. These are separate offline calculations.
Median Python CPU time was 8 ms for windows and 125 ms for curves with
turns. Dense floors can take much longer.

Across all 370 recorded full stone courses in those sets, including
mixed heights, all 4,674 grounded ticks in 23,936 moves admitted a chain
of witnesses in Stride replays. This checked each transition from the
actual position and speed. Separately, Minecraft Java 26.4.1 matched
134,176 ticks on the generated winning routes for 1…64 banks. Replay
checks the routes. The lower bound uses the tick contracts, a written
argument and executable checks.

## One loop instead of many parts

A look at the whole design on the local branch `study/foundations`. Nothing here
is a proof: sets leave out sneaking and ticks held back by a wall, and are merged
with a tolerance.

- **Sets that follow the map honestly find a route and a limit at once.** With no
  greed and ten million steps they ran out on 69 of 146 courses, so nothing they
  can do beats the record. Without the map it was 45. Where they did not run out,
  the total they had reached was still 89% to 92% of the record on maps, mixed
  courses and terrain. On the double neo it took 33,000 steps instead of 4,090,000.
- **The map loses its ticks on the ground.** On 55 routes and maps, 18% of ticks
  start on the ground and hold 62% of what the map misses. In 41% it misses
  nothing. Cells of half a block for all rooms cost five times the steps and gain
  one or two points. For rooms on the ground alone they gain about as much on
  routes for a third to a half more.
- **No part of the planner is needed much.** At ten million steps on 105 courses all
  parts together are 2.6% over the best known. Leaving out any one of them gives
  2.7% to 3.2%, and leaving out the map 3.3%.
- **The map is the better bound on long courses.** It says 88% of the record on maps
  where `flood` says 60%, with more steps. On short jumps `flood` settles 90 of
  152 and the map 23, since only `flood`, which `limit` has replaced since, knows where the player starts.

## A walk through the map's rooms

The local branch `study/ways` has a search that moves whole shapes of players through
the rooms of the map, with the map telling who may still be in time. It uses the map's
own list of moves and a formula for each tick, where the set search works out both
again with a solver. It is not in the planner. Its limits were wrong: it skipped paths
that it could not judge, so nobody may read them as limits.

- **It is not yet a better planner.** Instead of the set search it did better at ten
  million steps on one half of a sample, 1.5% over the best known against 1.7%, and worse
  on the other, 3.7% against 3.2%, and on held-out courses, 2.9% against 2.0%. Long
  winding routes lose. Half a sample was not enough to judge by.
- **When a path fails, find out where.** Asking the solver for the shortest beginning
  that nobody can follow, and dropping all that starts that way, took one course of 89
  ticks from 7 seconds to 0.75.
- **Runners look better than they are.** The map hopes for the best jump at any
  moment, and takes that back once someone jumps, up to 8 ticks at once. A search that
  goes by it keeps putting off the jump. Give each phase of a jump places of its own.
- **Say when you will jump: no gain.** One shape for each time to the next jump cost
  twice as much and sharpened the map by a tick or two.
- **Several shapes to a room help the map where players have different plans.** With up
  to 16, merged only when alike, a hairpin went from 102 to 114 of its 122 ticks for four
  times the work. In the planner that work was better spent elsewhere.
- **Check corners in the walk, not in the map.** Players slide along one axis and then
  the other. Without that rule the walk finds routes that cut corners, and the map
  hardly changes.
- **Beyond the map does not mean out of reach.** A map covers trips up to some length.
  Ruling out everything past that hid the best routes of two courses.
- **Never give the solver the same limit twice.** It copes badly with two that say the
  same.

## One list of moves for the map and the limits

[ways](engine/src/ways.rt) lists every move for a tick, in the order of the game.
[limit](engine/src/search/limit.rt) fills the rooms of the map with players by it.

- **Fill the rooms, and ask the map who is late.** On 58 courses it took less than half
  the time of the old fill without a map and was closer to the record on each kind: 99%
  against 95% on jumps, 90% against 82% on routes, 79% against 65% on real maps. It
  settled 26 against 21. Following single paths instead was worse where there is floor,
  since a runner has too many.
- **A path that nobody can judge is not a dead end.** The first version skipped them and
  settled more courses, wrongly.
- **Sneaking stops a player within 0.05 of a rim.** The game shortens the move in steps
  of a twentieth. Without that, everybody could stop anywhere, and the limits
  went slack.
- **Whoever is held at an edge crouches on the next tick.** So the next push is weak. If
  that is left out, players charge up speed at an edge and leave with it.
- **A second try needs a gap.** After a blocked move the game tries again from step
  height. Next to a tall wall that never helps, as its lower half is still in the way.
  A list that allowed it gave free sprint jumps along every wall. A maze then went from
  129 of its 167 ticks to 91.
- **The map for the planner leaves out holding at edges.** With it the map is slack, and
  routes got 0.6% longer.
- **A room nobody reached says nothing.** The map counts whoever crouches without need as
  standing. A look-up that did not know took their empty rooms for the goal.

## Proving the rules

What a tick does among cubes is proved from the code up, in
[Collide](engine/proofs/Collide.antt), [Moves](engine/proofs/Moves.antt),
[Ways](engine/proofs/Ways.antt) and [Pushes](engine/proofs/Pushes.antt).

- **Give each small step its own contract.** A tick of 250 lines cannot be proved in
  one go. Cut into named steps, most contracts prove themselves, and the last one only
  has to show that water, ladders and slime play no part.
- **Say exactly what the code does first, and what it means after.** The first part is
  about bits and needs no arithmetic. The second needs no code.
- **Headings are not quite of length one.** Minecraft looks up both parts in a table. For
  views turned round very many times the two are not a quarter turn apart. The longest
  of all 2^32 is 1.00000004, so the push has to be rounded up by a hair.
- **A run-time check that never fires is a cheap lemma.** Checking the length of the
  heading takes the place of a proof about sines.

## Planning

- **Pick the ticks that matter and steer the whole approach together.**
  On [a three-block runway](evaluation/challenges/jumps/neo/triple-three-run.course),
  the first move is backwards and sideways. The player then jumps twice,
  rounding a three-block wall in 25 ticks, one faster than the old record.
  Change only the first yaw from 221.02876° by +0.01° and the wall
  stops the player on tick 14. At −0.01° the footprint falls short of the
  landing sideways on tick 24. Both ±0.005° still work. Minecraft matched
  all five replays.
- **[Constrain](engine/src/search/approach.rt) the footprint** at the runway,
  both corners and the goal. On a drop, constrain it when the feet enter an
  opening and just before the head clears it. Leave the headings in between
  to the solver. On a straight run, try the twelve starting phases of a
  sprint jump with the strongest keys. These are guesses. Replay still
  has to check each tick.
- **Measured on the 172 open jumps.** At four million steps these guesses
  took the planner from 158 to 166 solved, saving 65 ticks on the 158 with
  routes in both runs. At 20,000 steps it went from 128 to 146, though
  [the chain](evaluation/challenges/jumps/neo/chain.course) and
  [soul sand](evaluation/challenges/jumps/surface/soul-sand.course)
  got slower. Trying the same guesses inside route shortening cost a tick
  on a tunnel, so they run once at the start.
- **One spare tick can simplify a course.** On one extreme course the fastest
  finishes needed 206 different endings. Allowing one more tick, a single
  ending served every arrival (`scratch:round6/limits`). How much a planner
  must remember depends on how close to optimal it has to be.
- **One tick near the fastest diagonal.** A checker must accept every climb
  in a narrow corridor about full diagonal flight. It may also accept
  other climbs if one extra run suffices.
  On this exponentially branching family, Θ(√N) states through N rises
  suffice and are necessary for a finite automaton reading just the
  gaps. With prescribed landing points, arbitrarily many earlier branches
  can remain necessary even after any fixed number of identical gaps.
  [Proofs and checks](evaluation/bound/SPARE.md) use the free horizontal model.
- **The best arrival for the next stone can lose the route.** Keeping every
  first jump that was best for some second stone still lost all routes to some
  third stones (`scratch:round3/eval`). Keep different arrivals.
- **Measure distance around walls, and count walls first.** This took
  held-out courses solved from 63 to 96 of 100. Crossings must outrank any
  detour, yet cost little once unavoidable, or mazes and neos fight.
- **Be greedy, then honest.** Doubling the assumed travel time finds a route
  quickly. Starting again at sprint-jump speed finds much shorter ones for
  the same total cost.
- **Old routes can be grafted onto a new start.** After the start changed,
  replanning left 37 of 438 routes slower than before. Solving for opening
  angles that meet the old route's place and speed a few ticks in, then
  keeping the rest, saved 36 of them in under a second. A route survives a
  small disturbance if there are a few free ticks before the next hard jump.

- **Boxes of any size cost little.** Sets, terrain, time left and the clock all
  took to boxes at any height with a feel of their own, without changing one
  digit of 963 stone results. Ladders and water need moves of their own, and
  only the guess has them. It solved 75 of 103 sections of real maps. The rest
  looked impossible, with goals inside closed houses.
- **Slow ground hides progress.** A player in berry bushes moves less than the
  search can tell apart in a tick, and looked stuck. Longer runs as one choice
  took the course from unsolved to 69 ticks.
- **Give sneaking its own share.** Offered everywhere, it crowded out better
  moves and took one neo from 28 ticks to 72. Tried alone once a route is known,
  it cost nothing. The same went for ducking in the search over sets, which now
  gets the last part of the budget where something hangs low.
- **Aim for every reachable height on full-block courses, not just flat floors.**
  On full-block worlds (`odd.is_empty()`), [aim.rt](engine/src/search/aim.rt)
  previously proposed analytical two-bend landings only at the player's own height
  and looped over buried `world.blocks` in `descent`. Using `course.stands` for
  all reachable flights up to 18 ticks while skipping interior flat-floor tiles
  solved all of `routes/*` at 4M (including `pillars/6` and `scatter/2`), moved
  4M from 424 to 426/451 (`maps` 10.1% to 7.6%, `heldout` 4.4% to 3.4%), and
  moved 10M from 431 to 433/451 (`terrain/natural-64` 3.1% to 1.6%, 19 courses
  beating recorded bests) at unchanged CPU.

- **Do not let the terrain heuristic phase through floors or jump under low
  ceilings.** On full-block worlds (`odd.is_empty()`),
  [terrain.rt](engine/src/search/terrain.rt) previously checked horizontal
  passage only at `a.top.max(b.top)`, letting multi-story drops fall straight
  through solid floors and letting hops jump up or across wide gaps under a
  2-high ceiling. Blocking same-column drops, checking parabolic drop passage
  (clear if either direct fall or a +1 jump arch fits), and capping hops under
  2-high ceilings solved all solvable `maps/*` at 10M (68/74, cutting `maps`
  excess from 5.2% to 3.6% and solving `maps/linkcraft-mcpro-io/4` 40 ticks
  faster than recorded, 156 to 116), reaching 440/457 solved at 10M (2.0%
  excess) and 3.2% at 4M.

Tried on the challenges and left out:

| Idea | Result |
|---|---|
| Softer takeoffs, walking and coasting in the search | Lost more courses than it gained. The solver now finds where to ease off on a two-block runway |
| Shortening a route by deleting ticks and nudging angles | Slightly worse at 100,000 ticks, 0.7% shorter at 500,000 (`scratch:extract/repair.rs`) |
| Restarting from landings on the best route | Longer routes than a fresh second pass |
| Two or three differently biased searches in turn | Four more courses of 418 than the best single one |
| A learned policy for the first route | Helped only below about 2 ms (`scratch:round3/learning`) |
| Merging grounded sets from different prefixes into one convex hull (`refine.rt`) | Mixed hulls lost realizability; −1 solved at 4M and 10M and 10–18% slower |

## Playing live

The [pilot](engine/src/pilot.rt) plans while the player moves. These ran in the
real game at 20 ticks a second, four at a time on 16 cores.

- **Thinking for one tick is enough to start.** With nothing recorded, 415 of
  419 courses reached the goal, 11% over the best known with thinking time
  included. All 101 held-out courses did, at 7%. The other four are courses the
  offline planner also misses in a normal search.
- **Replanning rides out damage.** On the 40 courses with painful falls, 38
  arrived with damage on, 16% over the best known.
- **One map for all searches.** With it the pilot takes 18% more than the best
  known time on 19 courses at 100,000 steps a tick, down from 22%. On 9 courses with
  ladders and water it takes 7%, down from 12%, most of it from one long ladder.
- **When the world changes, mend the map and keep the old route while it works.**
  On the 40 changing courses all arrive, where 37 did when it forgot everything,
  and what is lost against a player who knew falls from 6.9% to 3.0%. In the real
  game 40 of 40 arrive too, and not one tick differed from the simulation.
- **Answer a surprise in the same tick.** Every search used to start at least a tick
  ahead, so the first keys after a surprise were always the old ones. The game waits
  for keys anyway. Twelve milliseconds of thought give a route in time. Of 42 hits
  as hard as a zombie's, 22 left some way to the goal, and none of those was lost.
  The runs that arrived lost 18% to the hits, against 69% without that thought.
- **Without a way, go where a player can rest.** Landing is not resting. Many land on
  an edge and are past it in the same tick. A place counts if the player stays there
  with only sneak held. Once safe, do not hop about: each step throws away the long
  searches under way. Only move for ground nearer to the goal than ever.
- **What we hear late cannot be saved.** In the real game 63 of 65 changing courses
  arrive, and 14 of 22 under hits. From the tick on which the pilot heard of it, a
  search of 5 million steps found no way for any of the ten that fell. A tick earlier
  there was one.
- **Water can be foreseen.** Its way follows from the blocks, so the pilot plans in the
  world of each tick to come. Against 18 small worlds on a real server, 3,089 of 3,094
  cells went the same way at the same time, give or take a tick. All 12 floods arrive
  in the real game without one surprise. Without the forecast every new block of water
  is news and the map is thrown away each time. Three floods then took about half
  as long again, and the rest about the same.
- **Nothing here fears lava.** It counts as thick water, though it kills.
- **Water that is seen early or late shifts the forecast.** What the server does
  between ticks shows a tick sooner than what follows from a tick.
- **Depth hardly matters to the map.** Told apart by depth, water made thousands of
  small places. As one kind the map is several times cheaper.
- **It climbs and swims too.** Before it had a map, 24 of 24 courses with ice, slime,
  ladders, water and three real maps reached the goal, but 60% over the best known.
- **The first steps cost the most.** With the same total work, one long search
  before moving beat the pilot on 17 of 18 courses, by 7%. A longer look ahead
  cannot take back a wrong turn already made.
- **Never start more searches than there is time for.** On a busy machine they
  piled up until every answer came too late, and the player stood still for
  good. Each look ahead now waits for its last search to end, and the pilot
  measures how fast the machine really is.
- **A tight horizon can hide better routes.** Asking only for something faster
  than the record left 25 records standing that a free search beat, one by 16
  ticks. We have not looked into why.

### How late can we choose a side?

In [side-switch](evaluation/challenges/changing/side-switch.course) the
stone at (1,0,3) moves to (−1,0,3) on approach. At `49dd90c`, with 100,000
steps per tick in `practice`, the pilot reached (0,0,6) in 24 ticks if
the stone stayed put. When it moved after tick seven the pilot fell.
The same happened at 2,000, 10,000, 50,000 and 200,000 steps per tick.
The search from that point printed `ideal 0`. It had already committed
to the east. Measuring recoveries only from the moment of surprise
misses a choice made before then.

The [same seven inputs](engine/src/tests/findings.rt) work for either
outcome. Jump straight south with `wrj0` and hold `wr` six times. The
distance to either stone falls from 1.875 to 1.682 blocks on tick seven,
crossing the sight radius of 1.75. Turn due east or west for four ticks,
face south on tick 12, then sprint-jump back toward the middle at 15°
or −15° and hold that heading. Both finish in 24 ticks. Delaying the
turn one tick loses both landings. Minecraft 26.4.1 matched all 72 ticks
of the four replays with the destination stone in place throughout.

**Counting successful endings can favor the wrong opening.** Try yaws
from −15° to 15° by 5° for ticks 1–7, −90° to 90° by 45° for ticks
8–11, 0° on tick 12, and −30° to 30° by 15° for ticks 13–24. Hold
forward and sprint, jumping on ticks 1 and 13. All seven openings
cross the sight radius on tick seven. In order, they have 10, 7, 6,
3, 0, 0, 0 winning endings to the east and the reverse to the west.
Only the opening with three each covers both outcomes. It offers nine
pairs of replies, which we can find by testing the two sides separately.
Minecraft matched all 8,400 ticks. The uniqueness is only on this grid.

For a jump on tick one, **no common eight inputs can still make both
middle landings on tick 12**. The game resolves height first, so the
footprint must already overlap the stone after tick 11. The centers
needed in the two worlds differ by at least 0.39999 along X. After
tick eight only three free moves remain. Each air push is below 0.0261
per axis. Even charging 0.003 for a possible speed reset on each move,
rounding up to 0.03 and ignoring drag on the difference, the separation
is at most 2 × 0.03 × (1 + 2 + 3) = 0.36. There is no wall, step or
sneak hold in that part of the flight. This argument fixes the takeoff
and landing ticks. An earlier observation or a different approach can
change the answer.

The pilot gets no warning that a side swap is possible. To compare
planners, give both the same two possibilities, hide the outcome until
the sight test, and require identical inputs while observations agree.
Score both outcomes from the start. Also keep a blind trial to measure
the cost of guarding against changes that never come.

## Older bounds

These assume flat stone and are unproved.

- **Backward passes over grounded states** cut the summed gap on 84 flat
  courses from 300 ticks to 233, with eight directions
  (`scratch:round8/reach/refine.cpp`).
- **Bounds from eight directions do not carry over.** One wrongly excluded a
  12-tick jump that an exact angle makes. The eight-direction planner and its
  exhaustive bounds were removed after commit `d29c561`.
