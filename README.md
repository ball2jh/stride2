# Stride

Stride aims to build a general movement planner for Minecraft Java Edition.
Given the player's current position and momentum, the surrounding world
and a goal, what inputs should the player use next? We want one planner
that can handle both a precise jump and a long trip across unfamiliar
terrain, adapting as the player discovers more of the world.

Parkour is our first test bed. A one-tick delay or a small change in
landing position can decide whether the next jump is possible. Small,
repeatable courses let us isolate those effects, discover movement
techniques and measure how close a route comes to the fastest possible
time. The model covers every still block in the game: any shape, ice, slime,
honey, ladders, water, lava, webs and the rest.

A discovery can be useful even before it makes the planner faster.
For example, two wall impacts can leave a player at exactly the same
position and velocity but [change the next jump](FINDINGS.md).

A useful answer is a sequence of legal inputs that reaches a goal in a known
number of ticks. A stronger answer also bounds how many ticks any solution
needs under the same rules. Closing that gap is a research problem in its
own right.

## Work here

```sh
./stride setup
./stride help
```

Setup runs the checks. Subsequent edits need only `./stride check`. Use
`./stride bazel` for individual targets. The [movement rules](engine/src/rules.rt)
are a working example of Rattle contracts with AnTT [specs](engine/specs/).
The [language guide](.toolchain/rattle/docs/GUIDE.md) is available locally
after setup.

Use x86-64 Linux with AVX2, Git, Bash, GCC, flock and Bazel at the version
in [.bazelversion](.bazelversion). Bazelisk also works as `BAZEL=bazelisk`.
Arch's Bazel package uses JDK 21. A cold setup needs rustup, internet access,
32 GiB of memory and space for the compiler and Bazel outputs. Allow several
hours for the first bootstrap. Worktrees share the compiler in the user's
Stride cache. Only use trusted sources and caches with this
[research toolchain](https://github.com/anthropics/rattle#security-considerations).

## Plan a course

```sh
./stride plan evaluation/challenges/jumps/neo/double.course
./stride plan evaluation/challenges/jumps/basic/oblique.course --limit 40000000
./stride plan evaluation/challenges/jumps/basic/oblique.course --replay wrj-28.65,wr,wr,wr,wr,wr,wr,wr,wr,wr,wr,wr
```

A [course](evaluation/challenges/) has one `start 0 0 0`, any number of
`stone X Y Z` lines and one `goal X Y Z`. All three place full stone cubes.
`fill X Y Z X Y Z` places every cube between two corners. Other shapes are
defined first, then placed by name, one at a time or between two corners:

```
shape oak_slab 0,8,16 0,0,0,16,8,16
oak_slab 0 1 3
```

The numbers are sixteenths of a block: the heights of the shape's grid lines,
then each solid box from its lowest to its highest corner. Words after that say
how the block differs from stone, like `grip=0.98`, `climb` or `water=source`.
`./stride shape ice 'ladder[facing=north]'` prints the lines Minecraft's own
blocks give. The player starts
at rest on the center of the start block. Minimize the first tick grounded at
the goal's top height with the footprint overlapping it.

A mod may work the controls perfectly, but Minecraft's own movement code
must move the player. The [movement rules](engine/src/movement.rt) allow any
binary32 view angle and any set of direction, sprint, jump and sneak keys on
each tick. Auto-jump and the sprint window are off. The player wears nothing.

A route lists the held keys for each tick, then a view angle in degrees
(0 is south, 90 is west). Keys are `w`, `a`, `s`, `d`, `r` for sprint, `j`
for jump, `c` for sneak, or `x` for none. Without a number the view keeps its
last angle, initially 0. `/30` after it looks 30 degrees down, which steers a
swimmer. Replay prints the tick, the raw position and velocity bits, then
ground, sprint, hard wall hit and goal flags, and what else the game remembers.

The [planner](engine/src/search.rt) prints each faster route as it finds it.
`at` counts steps spent, about ten million a second. A step is one simulated
tick, or as much work on sets of players. The default `--limit` is 4,000,000,
and a search may run slightly over. `upper unknown` means no route was found
in that search.

The default horizon is 4,096 ticks. For a longer trip on static platforms,
give a larger `--horizon` and enough steps to find and fit the route. Save
the last route to a file so it can exceed the shell's argument limit.

```sh
./stride plan trip.course --horizon 100000 --limit 2000000 |
    awk '/^route / {word=$NF} END {if (!word) exit 1; print word}' > trip.route
./stride plan trip.course --replay @trip.route
```

Course files can list up to 2,097,152 blocks including expanded fills.
The long search starts on the ground. It proposes a path between platforms
and fits overlapping sections, carrying the actual player state across each
join. At a fork it can [choose the approach from the departure](FINDINGS.md#can-the-next-jump-choose-the-approach-to-a-fork)
or change a landing when the steering misses. It tries to skip level
stones while leaving room to recover speed. It stops at the first
verified finish. If this fails, the local
search can still try runs, collisions and other movement up to 4,096 ticks
with the remaining budget. To try the [large generated courses](evaluation/bound/test_journeys.py),
build `//evaluation/plan` and run `python evaluation/bound/test_journeys.py 100000`.

```sh
./stride bound evaluation/challenges/jumps/neo/double.course
```

This asks the opposite: how soon could anyone possibly arrive? It
[fills the course](engine/BOUNDS.md) with every player there could be. If the
answer is the time of the recorded route, nobody can beat it.

`./stride bound jumps/shape/stairs --moves 100000 --pursue 200000` asks
the [steering solver to try the earliest arrival](engine/BOUNDS.md#try-the-first-arrival).
On the stairs and in a 60-block tunnel this found
[faster routes](FINDINGS.md#following-the-first-arrival). A failed replay
leaves the time open. Ruling out every continuation from a shape lets the
search skip other arrivals inside it.

Offline experiments explore how much of a route can be solved
at once. One [fits jumps under low ceilings](FINDINGS.md#jumping-three-times-from-one-stone)
and replays the inputs. Another [represents arrivals as arcs](evaluation/bound/ARCS.md)
in a simplified steering model. On clear stone climbs a
[certificate for the whole course](engine/BOUNDS.md#a-platform-price-checked-two-rises-at-a-time)
can rule out faster routes by checking just three consecutive levels
at a time. To try the ceiling fit with NumPy and SciPy installed, run

```sh
./stride bazel build //evaluation/plan
python evaluation/bound/sequences.py evaluation/challenges/maps/lc-rank-viii/4.course
```

For some static layouts, `./stride plan COURSE --verify ROUTE` checks a
matching lower bound and replays the route without searching. The
[two-rise check](engine/BOUNDS.md#when-the-turn-costs-a-tick) decides
whether 18 ticks suffice on stone stairs with clear takeoffs. It tests
twelve inequalities on the two supporting blocks and the goal. It covers
every key, including sneak, and combines AnTT proofs with an executable
calculation and a written argument about the tick. The other special
bounds use projected rules.

Several searches share the budget. Each route they find is simulated before it
counts.

1. The planner first tries whole [approaches](engine/src/search/approach.rt).
   It varies the timing of a straight sprint or steers through several jumps
   together to climb a staircase, round a wall or fall through an opening.
   On a flat floor it can [choose which corners to pass](FINDINGS.md#steering-between-wall-corners)
   and fit all the turns together, running or sprint-jumping.
   On static stone it can [choose a sequence of supports](FINDINGS.md#choosing-where-to-land)
   by fitting a sideways shift to each whole flight. Under a low ceiling
   it can [mix runs, short jumps and crouched jumps](FINDINGS.md#what-two-numbers-can-carry-around-a-bend).
   It chooses timings by comparing progress and speed, then fits the
   turns in two dimensions. A [lower bound](engine/BOUNDS.md#turning-the-progress-axis)
   can also change the progress axis from stone to stone.
   On sparse chains it can [fit a whole line of jumps](FINDINGS.md#fitting-the-headings-of-a-whole-chain)
   and correct two headings per jump during replay.
   On long climbs it can [carry up to four turns](FINDINGS.md#how-many-arrivals-need-to-survive)
   between each pair of ledges, then replay a whole line from the start.
2. The [guess](engine/src/search.rt) tries single players. On longer trips
   it can first [chain whole jumps](engine/src/search/legs.rt), predicting
   where each will land and how fast the player will leave. If that fails,
   it tries [setting up the following jump](FINDINGS.md#what-does-the-following-jump-need)
   by choosing the landing point and run-up together. Only a replayed
   landing can start the next jump. The wider search also
   steers at launches, contacts and impacts. Both use
   [jump geometry](engine/src/search/aim.rt) and a
   [terrain map](engine/src/search/terrain.rt) of the cost to the goal.
   If neither finds a route, the planner can [aim one stand ahead](engine/src/search/stages.rt).
   It keeps a queue at each stand and gives different approaches a turn
   when the way onward proves difficult. On shaped blocks it keeps
   [exposed rims](FINDINGS.md#an-occupied-center-need-not-hide-the-floor)
   as targets. On a retry it [looks for room to pass a wall](FINDINGS.md#can-a-jump-go-around-the-wall)
   and aims at the edges of the next support. It can also
   [split each floor](engine/src/search/regions.rt) into the rectangles
   where the player fits, with a queue for each.
   With 6,000,000 steps or more it then searches
   [from landing to landing](FINDINGS.md#from-landing-to-landing), trying many
   jumps a little before any of them a lot.
3. The [relay](engine/src/search/relay.rt) shortens a long route in stretches,
   each starting from where the last one left the player. Then it tries
   [shortcuts](FINDINGS.md#what-momentum-does-a-known-ending-need)
   from the end backwards. It can land elsewhere with enough speed
   to make the rest of the route work with the same inputs. On static
   stone a [backward search](FINDINGS.md#which-arrivals-share-an-ending)
   also carries the range of positions and speeds that can make each
   later landing. The same calculation can find a retreat on the current
   stone or fit two jumps before any route is known.
4. The [refinement](engine/src/search/refine.rt) moves whole
   [sets of players](engine/src/sets.rt) at once. All players who jump on the
   same ticks and pass the same side of each wall form one convex set, and a
   small [solver](engine/src/reach.rt) finds how far it reaches. This finds the
   fastest routes. [Exact inputs](engine/src/search/plan.rt) follow by aiming
   again after every tick. Where something hangs low, the last of the budget
   goes to sets that may duck.

From 6,000,000 steps up, the planner first works out how long every place still
needs. The [map](engine/src/search/ebb.rt) runs whole crowds of players backwards
from the goal, one tick at a time. A quick pass from the player on tells how soon
each place can be reached, so the map only looks where a trip faster than the best
route could pass. If that is still too much, it looks around the best route first
and widens from there. The guess, a [crowd](engine/src/search/crowd.rt) of
simulated players and the sets then follow it.

Everything the map knows of a place depends on the blocks nearby. That makes it
quick to mend when some of them change. Ladders, water, webs and the like follow
rules of their own, so the map [tries them out](engine/src/search/soak.rt) on
single players. There it is only roughly right, and the last share of the time
goes to sets without it.

## Play live

```sh
./stride live --pilot routes/edge             # plan while playing, off screen
./stride live --pilot --damage --watch maps   # in a window, with fall damage
```

The [pilot](engine/src/pilot.rt) starts moving after a tick or two and keeps
planning as it goes. Time passes during a search, so each one starts from
where the player will be 1, 2, 4, 8, 16 or 32 ticks later. A better route is
taken up if the player is still on the way to where it starts.

A hit or a missing floor cannot wait for that. If something unexpected leaves no
way to the goal, the pilot thinks for about twelve milliseconds and answers in the
same tick. If it finds no way in that time, it heads for ground where a player can
rest, and goes on from there. Meanwhile some threads draw the map of the time left, which every
search shares once it is there. When blocks change, the map is mended and the old
route kept for as long as it still works.

Water and lava spread by fixed rules, so the pilot works out
[where they will be](engine/src/stream.rt) and plans in the world of each tick to
come. What it foresaw is no surprise when it happens. Any other block may change
too. It has to be seen first.

The [changing](evaluation/challenges/changing/) courses gain or lose blocks or are
flooded as the player comes near. `./stride live --pilot changing` plays them, and
`--hit 40` has the player struck every 40 ticks as hard as by a zombie. The [mod](evaluation/live/Live.java) only reports the player's
state and presses the keys it is told. `practice` in
[evaluation/pilot](evaluation/pilot/src/main.rt) runs the same pilot without
Minecraft, and gives the same answer every time.

## Measure the planner

```sh
./stride challenge                    # every open set, about ten seconds
./stride challenge jumps/neo maps     # some folders
./stride legs                         # whole maps, about five minutes
./stride legs lc-bonus-4 --limit 40000000 --save
```

[Challenges](evaluation/challenges/README.md) are named parkour jumps, routing
puzzles, sections of real parkour maps and natural terrain, each with the
fastest known route. `./stride vanilla` replays every one in Minecraft's player
code, and sends random players through cluttered worlds of every kind of block.
`TRIALS=7 ./stride vanilla` tries seven times as many. `./stride live --rate 100 --jobs 6` plays them in the whole game, a real
client joined to a real server, in about two minutes. It keeps its own copy of
the game in `scratch/live` and needs gamescope and a JDK 25. `--soft` draws without
the graphics card, which needs bubblewrap and Xvfb instead. The player starts
standing still. Every tick must match the planner to the last bit.

## Find your way around

The [engine](engine/src/lib.rt) is one library in layers. Each may use only
those above it.

| Module | Owns |
|---|---|
| [real](engine/src/real.rt) | The number type, and casts that say what they do |
| [rules](engine/src/rules.rt) | Scalar movement formulas, with proved rounding |
| [shape](engine/src/shape.rt) | Slabs, stairs, fences and every other block shape |
| [kind](engine/src/kind.rt) | What else a block does to a player |
| [world](engine/src/world.rt) | Which cell holds what |
| [collide](engine/src/collide.rt) | Moving a box among blocks |
| [fluid](engine/src/fluid.rt) | Depth and currents in water and lava |
| [passing](engine/src/passing.rt) | Webs, bubbles and others that a player moves through |
| [movement](engine/src/movement.rt) | Player state, inputs and one client tick |
| [stream](engine/src/stream.rt) | Where water and lava go next |
| [scene](engine/src/scene.rt) | The world as boxes and places to stand, for planning |
| [course](engine/src/course.rt) | A world with a goal, and the course file format |
| [table](engine/src/table.rt) | Look-ups and sums that are checked while running |
| [reach](engine/src/reach.rt) | How far a fixed timing can carry a player |
| [ways](engine/src/ways.rt) | Every way to move for one tick, for the map and the bounds |
| [span](engine/src/span.rt) | A shape of places and speeds that moves by a formula |
| [sets](engine/src/sets.rt) | One tick of movement for a whole set of players |
| [search](engine/src/search.rt) | Finding fast routes from any state. It proves nothing |
| [bounds](engine/BOUNDS.md) | Proved times for special cases. The rest are in [limit](engine/src/search/limit.rt) |
| [pilot](engine/src/pilot.rt) | Steering a moving player while still planning |
| [route](engine/src/route.rt) | Routes as text |

A new movement rule changes `rules`, `world`, `movement`, and `ways` and `sets`,
which restate movement for many players at once. A test follows random players to keep the two in
step. The ways behind the [bounds](engine/BOUNDS.md) must miss nobody, and
`./stride bound --players 200` tests that. A new planning idea changes only
search. Sets of players keep out of ladders, water and webs, and sneak only to
duck under things. There only the guess and the crowd find the way.

[Findings](FINDINGS.md) lists what we have learned, including ideas that did
not help.

Everything is plain Rattle, so the build proves that no integer overflows and
no index is out of bounds. One tick of movement is also proved to finish
without panicking, for any player, input and world. Among stone cubes it is proved
to follow a [short list of rules](engine/specs/Tick.antt) exactly, to the last bit. In
the search some of
those facts would be laborious to prove. There `xs[at(i)]` and `a.plus(b)` are
checked while running and stop the program if they fail, while a plain `xs[i]`
or `a + b` is proved. None of this says that a route is fast or that a rule
matches Minecraft. Replays test that.

[Evaluation](evaluation/) holds the planner, bound and pilot commands, the challenges,
the [comparison with Minecraft's player code](evaluation/vanilla/) and the
[live game](evaluation/live/).

## Research direction

Start with exact movement on a pinned game version and offline route search.
Aim for one planner that can return a replayable route under a deadline and
improve it with more computation. Live play adds observation and recovery
when the world changes. Keep game integration thin and independent of the
Rattle engine's predictions.

How much information about a landing does the rest of a route need?
Two arrivals can reach the same next stones yet differ in whether they
can finish on time. Can we share a continuation when one tick is affordable
and recover the distinctions that matter when trying to save it? Compare
against exhaustive search on small problems and test on unseen courses.
