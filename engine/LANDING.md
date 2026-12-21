# The landing study

An earlier study of consecutive 12-tick sprint jumps at one height, with
eight headings. It asks how much speed a player can carry out of a landing.
The [code](src/landing/) is self-contained. The planner does not use it.

## Replay a sprint jump

The [replay](src/landing/flight.rt) starts at rest on stone at the origin,
jumps on tick one and holds sprint and forward for 12 ticks. Supply one to
twelve yaws in 45° steps from −135° to 180°. The last yaw holds. Each extra
pair places a stone at (x, 0, z). For two to ten consecutive jumps, supply
12 yaws per jump. Each landing carries position and velocity into the next launch.

```sh
./stride jump 180 0 -3    # north to a landing
./stride jump 0,-90 2 1  # turn east on tick two and hit the side
```

Each row follows [north.trace](../evaluation/north.trace). Compare the raw bits
because tiny displacements can vanish on contact while velocity survives.
`./stride check` includes that replay and the contracts on gravity, interval
overlap and small displacements.

## Optimize a landing

`./stride land X Z EXIT` places one target stone and searches the same jump.
The footprint must overlap the target before and after the horizontal move
on tick 12. Repeat `--via X Z` to require intermediate stones in order.
Every jump must pass the same landing test.
The score is the dot product of final horizontal velocity with
Minecraft’s direction vector for EXIT. The winner includes a replay command.

```sh
./stride land 0 3 -90                 # jump south, carry speed east
./stride land 0 3 -90 --limit 100     # stop after 100 simulated ticks
./stride land 0 3 -90 --prefix 0,0    # commit the first two inputs
./stride land 0 7 0 --via 0 2 --yaws 0,180   # plan both jumps together
./stride land 0 7 0 --via 0 2 --yaws 0,180 --exhaustive
./stride land 0 6 0 --via 0 1 --support
./stride land 0 1 180 --via 0 3 --dual  # brake for a reversal
./stride land 0 3 0 --via 0 3 --via 0 1 --guided --limit 100000
```

The [search](src/landing.rt) shares prefixes and stops a path at a
missed landing. `--yaws` restricts choices after any fixed prefix.
Multi-jump runs default to 50 million simulated ticks. Override with `--limit`.
A timeout leaves the optimum open. Exact schedule counts appear when they
fit in 128 bits. Results apply only to the selected inputs and jump timing.

- `--box` (default) bounds each position and velocity component independently.
- `--clipped` also intersects position with each required landing.
- `--support` uses bounds on position minus a multiple of velocity to limit
  the speed compatible with contact.
- `--dual` adds [backward bounds](src/landing/dual.rt) from the exit
  through earlier landings. Each tick shares one steering choice across both
  axes. A velocity reset leaves less time to regain speed. Earlier landing
  positions limit where it could happen. These bounds cost extra time and
  memory per search.
- `--guided` uses the dual bounds and tries one route by aiming at each
  landing. Until it finds a route, it favors moves that carry the player
  close to the next stone. It then ranks moves by their exit speed bound.
  This can change which tied winner you see and costs time per tick.
- `--exhaustive` disables pruning by bounds.

`--prices` computes an experimental upper bound without searching or pruning.
For each target in route order, supply an X,Z pair before the landing move
and another after it. A positive price charges the high face and a negative
price charges the low face. Each axis's running sum from the end must stay
in [−2, 2]. This four-jump reversal gives about 0.24018836.

```sh
./stride land 0 1 180 --via 0 3 --via 0 1 --via 0 3 \
  --prices 0,-0.00108252,0,0,0,0,0,0.00988253,0,0,0,0,0,0,0,-0.00909531
```

The [steering contracts](specs/Lib.antt) use binary64 arithmetic.
For every heading, a velocity reset rules out another on the next tick
if collision preserves horizontal velocity. The [reset allowance](proofs/Resets.antt)
covers every nonadjacent reset pattern over rational costs. The other
[bound proofs](proofs/Lib.antt) also use rationals and assume valid
error budgets. The rounding allowances and their application throughout
the search remain unverified.

`./stride bench [STEPS]` compares the five strategies on the same
[courses](../evaluation/bench/src/main.rt) with 100,000 simulated ticks per
search by default. Try `./stride bench 100000 --mixed` for 180 reproducible
courses with varied headings and exits. Each has a known route withheld
from the planner.

CSV rows include a replayable command, initial upper bound, best score and
search time in nanoseconds. `first_at` and `best_at` count simulated ticks
to the first route and the reported winner (zero if absent). The opening
probe counts toward the tick budget. Only the subsequent tree search
accounts for schedules evaluated or excluded. `partial` means a route was
found before timeout. `unknown` means none was found in budget.

`./stride vanilla` compares replays, including optimized landings, against
headless Minecraft Java 26.4.1. This optional check uses JDK 25 (`STRIDE_JDK`),
curl and jq. The [runner](../evaluation/vanilla/check) downloads Mojang’s client
and Linux libraries into `scratch/` and verifies them against the pinned
release metadata. The [test world](../evaluation/vanilla/JumpWorld.java) runs
vanilla client ticks with keyboard input on a dry stone course.
