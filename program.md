# gs_autoresearch

Autonomous optimization of a tokamak coil design using the freegs Grad-Shafranov solver.
The LLM researcher modifies `optimize.py` each iteration to find a better coil configuration,
using differential evolution (DE) as the inner-loop optimizer.

## Setup

To set up a new experiment session, work with the user to:

1. **Agree on a run tag**: propose a tag based on today's date (e.g. `apr29`).
   The branch `gs_autoresearch/<tag>` must not already exist.
2. **Create the branch**: `git checkout -b gs_autoresearch/<tag>` from current master.
   If no git repo exists yet, run `git init && git add optimize.py program.md && git commit -m "init"` first.
3. **Read the in-scope files**:
   - `program.md` — this file.
   - `optimize.py` — the file you modify.
   Also read `../freegs/11-optimise-coils.py` for context on the physics problem.
4. **Initialize results.tsv**: create `results.tsv` with just the header row. The baseline will be recorded after the first run.
5. **Confirm and go**.

---

## The physics problem

We are optimising the coil positions of a small test tokamak to **minimize the maximum mechanical
force on any coil**, while ensuring the plasma boundary (LCFS) does not intersect the vessel wall.

The inner optimizer is **Differential Evolution (DE)** — a population-based gradient-free method.
Each DE "generation" produces N candidate equilibria; the Grad-Shafranov PDE is solved for each
to evaluate the objective.

The evaluation budget is fixed at `MAX_EVALS = 200` total equilibrium solves.
`MAXGEN` is derived automatically as `MAX_EVALS // N`, so the total work is always comparable
regardless of population size.

**Key API surface** (from `freegs.optimise`):

```python
# Controls (coil DOFs the optimizer may adjust)
opt.CoilRadius("P2U")      # radial position of coil P2U
opt.CoilHeight("P2L")      # vertical position of coil P2L
# Coil labels: P1L, P1U, P2L, P2U

# Objective components
opt.max_coil_force(eq)         # max force magnitude across all coils [N]
opt.no_wall_intersection(eq)   # returns inf if LCFS touches wall, else 0
opt.max_abs_coil_current(eq)   # max |current| across all coils [A]

# Combine objectives
opt.weighted_sum(f1, f2)                       # equal weights
opt.weighted_sum((f1, 1.0), (f2, 1e-6))        # explicit weights

# Run the optimizer
best_eq = opt.optimise(eq, controls, measure, N=N, maxgen=MAXGEN, CR=CR, F=F)
```

---

## What you can and cannot change

**You CAN modify** `optimize.py`:
- Anything in the *Hyperparameters* section at the top (the only section that matters).
- `CONTROLS` — which coils and DOFs to optimize (add/remove CoilRadius/CoilHeight).
- `MEASURE` — the objective function (change weights, add/remove components).
- `N`, `CR`, `F` — DE algorithm parameters.
- `NX`, `NY` — grid resolution (smaller = faster solves, more evals per budget).
- `PAXIS`, `IP`, `VACUUM_F` — plasma scenario parameters.
- `XPOINTS`, `ISOFLUX` — constraint locations for the MHD equilibrium.

**You CANNOT**:
- Change `MAX_EVALS` (this is the fixed budget, the analog of `TIME_BUDGET`).
- Modify the output format of the lines printed after `---` (these are parsed for results).
- Replace freegs with another solver or install new packages.
- Change the `tokamak = freegs.machine.TestTokamak()` machine definition.

---

## Running an experiment

```bash
python optimize.py > run.log 2>&1
```

Extract results:
```bash
grep "^best_force:\|^wall_status:" run.log
```

If the grep is empty, the run crashed. Check:
```bash
tail -n 30 run.log
```

---

## Output format

A successful run prints after the `---` separator:

```
---
best_force:    1.234567e+05
initial_force: 2.345678e+05
improvement:   47.37%
wall_status:   ok
num_evals:     200
wall_seconds:  87.3
N:             10
MAXGEN:        20
CR:            0.30
F:             1.00
NX:            65
NY:            65
```

The **primary metric is `best_force`** — lower is better.
`wall_status` must be `ok` (not `wall_intersect`) for the result to count.

---

## Logging results

Record every run in `results.tsv` (tab-separated, no commas in descriptions).

Header and columns:

```
commit	best_force	num_evals	status	description
```

1. git commit hash (7 chars) — use `git rev-parse --short HEAD`
2. `best_force` value (e.g. `1.234567e+05`) — use `0.000000e+00` for crashes
3. `num_evals` (integer)
4. status: `keep`, `discard`, or `crash`
5. short description of what was tried

Example:
```
commit	best_force	num_evals	status	description
a1b2c3d	2.345678e+05	200	keep	baseline
b2c3d4e	1.987654e+05	200	keep	add CoilHeight P2U to controls
c3d4e5f	2.400000e+05	200	discard	increase CR to 0.8 (worse)
d4e5f6g	0.000000e+00	0	crash	add P1L radius (OOM or solver diverged)
```

Do NOT commit `results.tsv` — leave it untracked.

---

## The experiment loop

```
LOOP FOREVER:

1.  Read current git state (branch, last commit).
2.  Form a hypothesis: what change might reduce best_force?
    Ideas to explore:
    - Add more coil DOFs to CONTROLS (P1L, P1U heights/radii)
    - Change DE parameters: larger N (more diversity), smaller N (more gens),
      higher F (more aggressive mutation), lower CR (less crossover)
    - Use a coarser grid (NX=NY=33) to allow more effective evaluations
    - Change objective weights: penalize wall intersection more, or add
      current minimization as a secondary objective
    - Adjust XPOINTS/ISOFLUX to shape the plasma differently
    - Adjust PAXIS or IP to change the plasma scenario
3.  Edit optimize.py with the experimental change.
4.  git commit the change.
5.  Run: python optimize.py > run.log 2>&1
6.  Read results: grep "^best_force:\|^wall_status:\|^improvement:" run.log
7.  If crash, read tail -n 30 run.log and fix or skip.
8.  Record results in results.tsv.
9.  If best_force improved AND wall_status=ok → KEEP (advance branch).
    Otherwise → DISCARD (git reset --hard HEAD~1).
```

**NEVER STOP**. Once the loop starts, run autonomously until interrupted.
Each experiment takes 1–5 minutes depending on grid size and N*MAXGEN.
Do not ask "should I continue?" — just keep going.

If you run out of obvious ideas:
- Try combinations of previous near-misses.
- Try more radical changes: all four coils free, very coarse grid with large N, different plasma shapes.
- Read freegs source code for additional objective functions or control types.
- Think about the physics: why does a particular coil placement reduce force?

**Timeout**: If a run exceeds 15 minutes, kill it (`Ctrl-C`) and treat as a crash.

**Simplicity criterion**: A small improvement that adds complexity is not worth it.
Removing a control and getting equal results is a win — simpler is better.
