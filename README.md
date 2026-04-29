# gs_autoresearch

Autonomous tokamak coil design optimization using the freegs Grad-Shafranov solver.
Inspired by Karpathy's autoresearch code.

The idea: give an AI agent a small but real MHD equilibrium optimization setup and let it
experiment autonomously. It modifies `optimize.py`, runs the differential evolution
optimizer, checks if the maximum coil force improved, keeps or discards the change,
and repeats. You come back later to a log of experiments and (hopefully) a better coil design.

## How it works

Three files:

- **`optimize.py`** — the single file the agent edits. Contains the full tokamak setup,
  DE optimizer call, and result printing. Everything is fair game: coil DOFs, DE parameters,
  grid resolution, objective function, plasma scenario. **This is iterated on by the agent**.
- **`program.md`** — instructions for the agent. Sets up the experiment loop: hypothesize,
  edit, commit, run, log, keep or discard. **This is iterated on by the human**.
- **`results.tsv`** — untracked tab-separated log of every run (commit, best_force,
  num_evals, status, description).

The evaluation budget is fixed at **`MAX_EVALS = 200` total equilibrium solves** (the
analog of the 5-minute time budget in autoresearch). `MAXGEN` is derived automatically
as `MAX_EVALS // N`, so the total work is always comparable regardless of population size.

The metric is **`best_force`** (maximum mechanical force on any coil, in Newtons) — lower
is better. The plasma boundary must not intersect the wall (`wall_status: ok`).

## Physics background

The [Grad-Shafranov equation](https://en.wikipedia.org/wiki/Grad%E2%80%93Shafranov_equation)
describes the MHD equilibrium of a tokamak plasma. Solving it requires specifying:

- The coil geometry and currents (which determine the external magnetic field)
- The plasma current and pressure profiles
- Boundary conditions (X-points, isoflux constraints)

Given a solved equilibrium, mechanical forces on the coils can be computed. These forces
must be withstood by the coil support structure — minimizing them reduces engineering cost
and stress. The optimizer searches over coil positions to find a geometry with lower forces
while keeping the plasma boundary inside the vessel wall.

## Quick start

**Requirements:** Python 3.10+, freegs installed (`pip install freegs`).

```bash
# Run a single optimization experiment (~2–5 min depending on grid size)
python optimize.py

# Extract the key result
grep "^best_force:\|^wall_status:" run.log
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
optimize.py     — tokamak setup, DE optimizer, result output  (agent modifies this)
program.md      — agent instructions
results.tsv     — experiment log (untracked)
```

## Design choices

- **Single file to modify.** The agent only touches `optimize.py`. Diffs are small and reviewable.
- **Fixed evaluation budget.** `MAX_EVALS = 200` equilibrium solves, always. This makes
  experiments directly comparable regardless of what the agent changes (grid resolution,
  population size, number of controls, etc.).
- **Self-contained.** Depends only on freegs and the Python standard library. No GPUs,
  no distributed setup — just a CPU and the Grad-Shafranov solver.

## License

MIT
