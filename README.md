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
pair places a stone at (x, 0, z). Supply exactly 24 yaws to jump again on
tick 13 from the first landing, carrying position and velocity forward.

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
on tick 12. Add `--via X Z` to require a middle landing there on tick 12
and apply the same test to the final stone on tick 24.
The score is the dot product of final horizontal velocity with
Minecraft’s direction vector for EXIT. The winner includes a replay command.

```sh
./stride land 0 3 -90                 # jump south, carry speed east
./stride land 0 3 -90 --limit 100     # stop after 100 simulated ticks
./stride land 0 3 -90 --prefix 0,0    # commit the first two inputs
./stride land 0 7 0 --via 0 2 --yaws 0,180   # plan both jumps together
./stride land 0 7 0 --via 0 2 --yaws 0,180 --exhaustive
```

The [search](engine/src/landing.rt) shares prefixes and bounds position and
velocity on each axis through the final landing. `--yaws` restricts choices
after any fixed prefix. `--exhaustive` disables the bounds. Both searches
stop a path when it misses a required landing.

Two-jump runs default to 50 million simulated ticks. Override with `--limit`.
A positive remaining count means the search is incomplete. Optimality and
unreachability apply only to the selected inputs and fixed jump timing.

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
