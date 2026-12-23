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
  neos, tight run-ups, chains, drops, unusual techniques and other block
  shapes.
- `routes` tests finding the way through hairpins, forks, mazes, towers,
  one-way drops and scattered islands.
- `maps` holds sections cut from real parkour maps, with the map name and
  coordinates. They were found automatically and may skip the intended path.
- `terrain` has patches of generated Minecraft worlds and long journeys.
- `heldout` mirrors `routes` with other seeds. Run it by name to confirm a
  finished change, never to tune one.

The table compares route length with the best known. `./stride check` replays
every recorded route, `./stride vanilla` replays them in Minecraft's player code
and `./stride live` plays them in the whole game.
Except for the constructed routes and jumps, courses our planners could not
solve were mostly left out, so the sets understate what is hard. Fall
damage is ignored. Some terrain and drops would hurt a survival player.

[make/routes.py](make/routes.py) generates a fresh routing set from a seed.
Replace `heldout` with one whenever it has influenced a design.
[make/maps.py](make/maps.py) cuts new sections out of Minecraft saves.

All but `jumps/shape` use only full cubes. Of 1,058 jump sequences found in 32 local maps,
355 had nothing else nearby. Adding slabs, water, ladders, stairs, walls,
fences, panes, carpets and trapdoors would raise that to 669.
