# Working on Stride

Read the [README](README.md) for the aim and entry point. Use independent
judgment. Existing algorithms, boundaries and tools are open to challenge.

After `./stride setup`, consult the pinned [Rattle skill](.toolchain/skills/rattle/SKILL.md)
for `.rt` code, contracts and invariants, and the [AnTT skill](.toolchain/skills/antt/SKILL.md)
for `.antt` definitions, proofs and diagnostics. Run checks with `./stride check`
or use `./stride bazel` for individual targets.

- Look for a better formulation of the problem before optimizing a search.
  Compare ideas under the same rules and compute budget. Check prior work
  before claiming novelty.
- Follow surprising movement back to the game rule that causes it. Try to
  isolate the effect in a small replay pair and find where it stops working.
  A result specific to Minecraft is worth keeping.
- Keep the evidence straight. A proof establishes its stated contract.
  Independent vanilla replay tests the model. A search timeout says nothing
  about impossibility. State the assumptions behind a bound or record.
- Keep the [module order](README.md#find-your-way-around). Movement rules have
  one home, checked against Minecraft. Search may guess, but only a simulated
  tick produces a route, and only bounds may rule one out.
- Judge a planning idea with `./stride challenge` before and after. Keep it if
  it helps, and delete it with its options if it does not. Confirm a finished
  change on `heldout`. Add a challenge when something new breaks.
- Write plain Rattle, without the Rust dialect. Prefer a proof to a run-time
  check, always in the movement layers and where it comes cheaply in the
  search. Mark a small helper `#[total]` so that it cannot loop by mistake.
- Let types, code, contracts and executable cases carry what they can.
  Explain surprising behavior and hard-won reasoning once, near its use.
  Remove obsolete explanations as freely as obsolete code.
- Use ignored `scratch/` or a branch for investigations. When one ends, move
  its lesson to [FINDINGS.md](FINDINGS.md), a test or a challenge, then delete
  it. Read that file before starting. No report is expected for routine work.

Useful local references, when relevant, are the sibling `stride-lab/parkour`
prototype, `stride/modules/vanilla-oracle` for headless Minecraft, and
`shakey/RESEARCH.md` §13 plus `stride/experiments/studies/arrival-composition`
for reachability. These are prior work, with their own assumptions.
