# Working on Stride

Read the [README](README.md) for the aim and entry point. Use independent
judgment. Existing algorithms, boundaries and tools are open to challenge.

- Look for a better formulation of the problem before optimizing a search.
  Compare ideas under the same rules and compute budget. Check prior work
  before claiming novelty.
- Keep the evidence straight. A proof establishes its stated contract.
  Independent vanilla replay tests the model. A search timeout says nothing
  about impossibility. State the assumptions behind a bound or record.
- Let types, code, contracts and executable cases carry what they can.
  Explain surprising behavior and hard-won reasoning once, near its use.
  Remove obsolete explanations as freely as obsolete code.
- Use ignored `scratch/` or a branch for investigations. Preserve significant
  findings by subject, with enough evidence to reproduce them. Keep session
  history in Git and discussions. No report is expected for routine work.

Useful local references, when relevant, are the sibling `stride-lab/parkour`
prototype, `stride/modules/vanilla-oracle` for headless Minecraft, and
`shakey/RESEARCH.md` §13 plus `stride/experiments/studies/arrival-composition`
for reachability. These are prior work, with their own assumptions.
