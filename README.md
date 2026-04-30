# gs_autoresearch

Philip Mocz (2026)

Autonomous tokamak coil design optimization using the
[freegs](https://github.com/freegs-plasma/freegs) Grad-Shafranov solver.
Inspired by [Karpathy's autoresearch](https://github.com/karpathy/autoresearch).

The idea: give an AI agent a small but real MHD equilibrium setup and let it experiment
autonomously. Each run is a single Grad-Shafranov solve with a specific coil geometry. The
agent proposes a geometry, runs the simulation, checks if the maximum coil force improved,
keeps or discards the change, and repeats. You come back later to a log of experiments and
(hopefully) a better coil design. **The agent is the optimizer.**

## How it works

Three files:

- **`optimize.py`** — the single file the agent edits. Contains the coil geometry, plasma
  parameters, and constraint locations. One run = one solve. **This is iterated on by the agent**.
- **`program.md`** — instructions for the agent. Sets up the experiment loop: hypothesize,
  edit, commit, run, log, keep or discard. **This is iterated on by the human**.
- **`results.tsv`** — untracked tab-separated log of every run (commit, max_force,
  wall_status, status, description).

Each run takes ~10–60 seconds. The metric is **`max_force`** (maximum mechanical force on
any coil, in Newtons) — lower is better. The plasma boundary must not intersect the wall
(`wall_status: ok`).

## Physics background

The [Grad-Shafranov equation](https://en.wikipedia.org/wiki/Grad%E2%80%93Shafranov_equation)
describes the MHD equilibrium of a tokamak plasma. Solving it requires specifying:

- The coil geometry and currents (which determine the external magnetic field)
- The plasma current and pressure profiles
- Boundary conditions (X-points, isoflux constraints)

Given a solved equilibrium, mechanical forces on the coils can be computed. These forces
must be withstood by the coil support structure — minimizing them reduces engineering cost
and stress. The AI agent searches over coil positions to find a geometry with lower forces
while keeping the plasma boundary inside the vessel wall.

## Quick start

**Requirements:** Python 3.10+, freegs installed (`pip install freegs`).

```bash
# Run a single simulation (~10–60s depending on grid size)
python optimize.py

# Extract the key result
grep "^max_force:\|^wall_status:" run.log
```

## Running the agent

Point your Claude/Codex agent at this directory (and `program.md`), then prompt:

```
Have a look at program.md and let's kick off a new experiment. Do the setup first.
```

The agent will create a git branch, establish a baseline run, and then loop autonomously:
modify `optimize.py` → run → log → keep or discard → repeat.

## Project structure

```
optimize.py     — coil geometry, plasma params, single solve, result output  (agent modifies this)
program.md      — agent instructions
results.tsv     — experiment log (untracked)
```

## Example

Best equilibrium found — flux surface contours, coil/wall geometry, and safety factor profile:

![Best equilibrium](best_equilibrium.png)

Coil trajectory across agent iterations (R, Z positions of the P2U/P2L coil pair):

![Coil trajectory](coil_trajectory.png)

Optimization progress — max coil force over iterations:

![Progress](progress.png)

## Design choices

- **Single file to modify.** The agent only touches `optimize.py`. Diffs are small and reviewable.
- **One run, one solve.** Each experiment is a single equilibrium solve (~10–60s). The agent
  is the search algorithm — it reads results, forms a hypothesis, and picks the next design.
- **Self-contained.** Depends only on freegs and the Python standard library. No GPUs,
  no distributed setup — just a CPU and the Grad-Shafranov solver.

## License

MIT
