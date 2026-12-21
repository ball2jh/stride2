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

## First movement problem

Reproduce [a northward sprint jump](evaluation/north.trace) in Rattle.
Compare the raw position and velocity bits and ground flag after each tick.
On landing, Minecraft can suppress tiny displacements while retaining velocity.
A tolerance would hide that difference. Then vary the inputs and check new
predictions against vanilla before widening the search.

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
