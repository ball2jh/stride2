# Challenges

```sh
./stride challenge                      # every open set
./stride challenge jumps/neo maps       # some folders
./stride challenge --limit 1000000 --save   # record faster routes
./stride plan evaluation/challenges/jumps/neo/double.course
```

Each challenge is a course file with a short description and the fastest
known route. `# best unknown` marks a course nobody has solved here, which
does not make it impossible.

- `jumps` holds named jumps, including long gaps, diagonals, low ceilings,
  neos, tight run-ups, chains, drops, unusual techniques, other shapes and
  surfaces, climbing, swimming and things to push through.
- `routes` tests finding the way through hairpins, forks, mazes, towers,
  one-way drops and scattered islands.
- `maps` holds sections cut from real parkour maps, with the map name and
  coordinates. They were found automatically and may skip the intended path.
- `mixed` holds sections of real maps with every kind of block they had. Goals
  that no search reached were left out, often because they sat inside a house.
- `chains` holds long sections of real maps where few platforms can be left out.
  Each was found by going from platform to platform. The planner gets only the
  course and must discover its own sequence of landings. Try a smaller step
  budget to see how quickly it can find a first route.
- `long` holds stretches of 18 to 37 jumps, found the same way.
- `whole` holds all eleven of LinkCraft's bonus maps, with the checkpoints their
  makers numbered. `./stride legs` plans from each to the next. Hardly any leg
  is solved yet. No leg starts or ends in a sealed room, but nobody has shown
  that each one works in a world that stands still, with doors open and pistons
  as they were saved.
- `terrain` has patches of generated Minecraft worlds and long journeys.
- `changing` courses gain or lose blocks once the player is within five blocks, or
  another distance that `sight` gives. In `under` the floor goes from under the
  player's feet, and in `flood` water comes down a slope or across a plain.
  Only the pilot plays them: `./stride bazel run //evaluation/pilot -- practice
  COURSE STEPS_PER_TICK`. It prints when it arrived and the `ideal`, found by a
  long search from where it saw the change. `later stone X Y Z`,
  `later air X Y Z` or `later` with the name of a shape says what changes.
- `heldout` mirrors `routes` with other seeds. Run it by name to confirm a
  finished change, never to tune one. `heldout/chains` and `heldout/long` are
  from maps that `chains` and `long` leave out.

The table compares route length with the best known. `./stride check` replays
every recorded route, `./stride vanilla` replays them in Minecraft's player code
and `./stride live` plays them in the whole game.
In `mixed` and `terrain`, courses our planners could not solve were mostly left
out, so those sets understate what is hard. Fall
damage is ignored. Some terrain and drops would hurt a survival player.

[make/routes.py](make/routes.py) generates a fresh routing set from a seed.
Replace `heldout` with one whenever it has influenced a design.
[make/maps.py](make/maps.py) cuts new sections out of Minecraft saves. With
`--all` it asks Minecraft what every block is.
[make/chains.py](make/chains.py) finds the `chains`, and `long` with
`--long`. Look at what it cuts, since some of it is scenery. Sections cut by it should
replace those in `maps` and `mixed`, not add to them.
[make/whole.py](make/whole.py) takes whole maps with numbered checkpoints.
[make/changing.py](make/changing.py) makes courses that change on the way, and
[make/floods.py](make/floods.py) those with water.
