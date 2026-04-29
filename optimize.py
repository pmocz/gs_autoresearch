#!/usr/bin/env python
"""
Tokamak coil optimization script. Single-file.
Usage: python optimize.py
"""

import time
import freegs
from freegs import optimise as opt

# ---------------------------------------------------------------------------
# Hyperparameters (edit these — this is the only section you should modify)
# ---------------------------------------------------------------------------

# Grid resolution (lower = faster solves, less accurate)
NX = 65         # Radial grid points
NY = 65         # Vertical grid points

# Plasma parameters
PAXIS = 1e3     # Plasma pressure on axis [Pascals]
IP = 2e5        # Plasma current [Amps]
VACUUM_F = 2.0  # Vacuum f = R * Bt

# X-point and isoflux constraint locations
XPOINTS = [
    (1.1, -0.6),
    (1.1,  0.6),
]
ISOFLUX = [
    (1.1, -0.6, 1.1, 0.6),
    (1.7,  0.0, 0.84, 0.0),
]

# Differential Evolution parameters
N = 10          # Population size (must be >= 4)
CR = 0.3        # Crossover probability [0, 1]
F = 1.0         # Differential weight [0, 2]

# Evaluation budget: total equilibrium solves allowed.
# MAXGEN is derived as MAX_EVALS // N so the total work is always fixed.
MAX_EVALS = 200

# Controls: which coil degrees of freedom to optimize
# Available coils: P1L, P1U, P2L, P2U
# Available DOFs: opt.CoilRadius(label), opt.CoilHeight(label)
CONTROLS = [
    opt.CoilRadius("P2U"),
    opt.CoilRadius("P2L"),
    opt.CoilHeight("P2L"),
]

# Objective function to minimize (a callable taking an Equilibrium)
# Built-ins: opt.max_coil_force, opt.no_wall_intersection, opt.max_abs_coil_current
# Combine with: opt.weighted_sum(f1, f2) or opt.weighted_sum((f1, w1), (f2, w2))
MEASURE = opt.weighted_sum(opt.max_coil_force, opt.no_wall_intersection)

# ---------------------------------------------------------------------------
# Fixed setup: tokamak, equilibrium, initial solve  (do not modify)
# ---------------------------------------------------------------------------

t_start = time.time()

tokamak = freegs.machine.TestTokamak()

eq = freegs.Equilibrium(
    tokamak=tokamak,
    Rmin=0.1, Rmax=2.0,
    Zmin=-1.0, Zmax=1.0,
    nx=NX, ny=NY,
    boundary=freegs.boundary.freeBoundaryHagenow,
)

profiles = freegs.jtor.ConstrainPaxisIp(eq, PAXIS, IP, VACUUM_F)

constrain = freegs.control.constrain(
    xpoints=XPOINTS, isoflux=ISOFLUX, gamma=1e-17
)

freegs.solve(eq, profiles, constrain)

initial_force = opt.max_coil_force(eq)
initial_wall  = opt.no_wall_intersection(eq)
t_after_init = time.time()

print(f"Initial solve done in {t_after_init - t_start:.1f}s")
print(f"Initial max coil force: {initial_force:.6e} N")
print(f"Initial wall intersection: {initial_wall}")

# ---------------------------------------------------------------------------
# Optimization
# ---------------------------------------------------------------------------

MAXGEN = max(1, MAX_EVALS // N)
print(f"Running DE: N={N}, MAXGEN={MAXGEN}, CR={CR}, F={F}, total_evals~{N*MAXGEN}")

best_eq = opt.optimise(
    eq,
    CONTROLS,
    MEASURE,
    N=N,
    maxgen=MAXGEN,
    CR=CR,
    F=F,
    monitor=None,
)

# ---------------------------------------------------------------------------
# Results  (do not modify the format of the lines below the "---" separator)
# ---------------------------------------------------------------------------

t_end = time.time()
best_force = opt.max_coil_force(best_eq)
best_wall  = opt.no_wall_intersection(best_eq)
num_evals  = N * MAXGEN

status = "ok" if best_wall == 0.0 else "wall_intersect"

print("---")
print(f"best_force:    {best_force:.6e}")
print(f"initial_force: {initial_force:.6e}")
print(f"improvement:   {100*(initial_force - best_force)/initial_force:.2f}%")
print(f"wall_status:   {status}")
print(f"num_evals:     {num_evals}")
print(f"wall_seconds:  {t_end - t_start:.1f}")
print(f"N:             {N}")
print(f"MAXGEN:        {MAXGEN}")
print(f"CR:            {CR}")
print(f"F:             {F}")
print(f"NX:            {NX}")
print(f"NY:            {NY}")
