# Stride

How fast can a player move through a Minecraft world, and how close can we
get to proving it? Stride uses Minecraft Java Edition as a laboratory for
motion planning. We want to discover new movement techniques and algorithms,
explain why they work, and reproduce their results in the game.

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
`./stride bazel` for individual targets. The [evaluation package](evaluation/)
is a working example of a Rattle contract, AnTT proof automation and tests.
The [language guide](.toolchain/rattle/docs/GUIDE.md) is available locally
after setup.

Use x86-64 Linux with AVX2, Git, Bash, GCC, flock and Bazel at the version
in [.bazelversion](.bazelversion). Bazelisk also works as `BAZEL=bazelisk`.
Arch's Bazel package uses JDK 21. A cold setup needs rustup, internet access,
32 GiB of memory and space for the compiler and Bazel outputs. Allow several
hours for the first bootstrap. Worktrees share the compiler in the user's
Stride cache. Only use trusted sources and caches with this
[research toolchain](https://github.com/anthropics/rattle#security-considerations).

## Replay a sprint jump

The [Rattle engine](engine/src/lib.rt) starts at rest on stone at the origin,
jumps on tick one and holds sprint and forward for 12 ticks. Supply one to
twelve yaws in 45° steps from −135° to 180°. The last yaw holds. Each extra
pair places a stone at (x, 0, z). For two to ten consecutive jumps, supply
12 yaws per jump. Each landing carries position and velocity into the next launch.

```sh
./stride jump 180 0 -3    # north to a landing
./stride jump 0,-90 2 1  # turn east on tick two and hit the side
```

Each row follows [north.trace](evaluation/north.trace). Compare the raw bits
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

The [search](engine/src/landing.rt) shares prefixes and stops a path at a
missed landing. `--yaws` restricts choices after any fixed prefix.
Multi-jump runs default to 50 million simulated ticks. Override with `--limit`.
A timeout leaves the optimum open. Exact schedule counts appear when they
fit in 128 bits. Results apply only to the selected inputs and jump timing.

- `--box` (default) bounds each position and velocity component independently.
- `--clipped` also intersects position with each required landing.
- `--support` uses bounds on position minus a multiple of velocity to limit
  the speed compatible with contact.
- `--dual` adds [backward bounds](engine/src/landing/dual.rt) from the exit
  through earlier landings. Each tick shares one steering choice across both
  axes. A velocity reset leaves less time to regain speed. Earlier landing
  positions limit where it could happen. These bounds cost extra time and
  memory per search.
- `--guided` uses the dual bounds and tries one route by aiming at each
  landing. Until it finds a route, it favors moves that carry the player
  close to the next stone. It then ranks moves by their exit speed bound.
  This can change which tied winner you see and costs time per tick.
- `--exhaustive` disables pruning by bounds.

The [proofs](engine/proofs/Lib.antt) cover the rational steps behind the
support and dual bounds given a valid error budget. The binary64 rounding
allowances and their application throughout the search remain unverified.

`./stride bench [STEPS]` compares the five strategies on the same
[courses](evaluation/bench/src/main.rt) with 100,000 simulated ticks per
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
curl and jq. The [runner](evaluation/vanilla/check) downloads Mojang’s client
and Linux libraries into `scratch/` and verifies them against the pinned
release metadata. The [test world](evaluation/vanilla/JumpWorld.java) runs
vanilla client ticks with keyboard input on a dry stone course.

## Research direction

Start with exact movement on a pinned game version and offline route search.
Aim for one planner that can return a replayable route under a deadline and
improve it with more computation. Live play adds observation and recovery
when the world changes. Keep game integration thin and independent of the
Rattle engine's predictions.

A promising open question is how to carry **position and momentum together**
across successive landings. Can a bound eliminate whole families of impossible
trajectories without excluding the fastest feasible one? Compare against
exhaustive search on small problems and test generalization on unseen courses.
