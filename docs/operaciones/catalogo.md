# Catálogo de operaciones

> Spec 006, parte B (RF-6, RF-7). Escrito desde el registro (`ogr_fem2d/api/catalog.py`): un test
> comprueba que esta página es la del código. Las descripciones son las de cada operación, en
> inglés, como las ve un agente por el servidor MCP.

Cada operación se llama igual desde Python (`api.call(ws, nombre, **argumentos)`), la línea de
órdenes (`python -m ogr_fem2d.cli call nombre --json '{…}'`) y el servidor MCP (una herramienta por
operación). Un argumento que no existe se rechaza por su nombre. Los valores van en m, kN, kPa y kN/m³;
la tensión de campo y los resultados, en compresión positiva. «Edita» quiere decir que es un paso de
deshacer (`project_history`).

## analysis

### `analysis_configure` (edita)

Change how every stage is solved (the same for all the stages):
tolerance (the norm of the unbalanced force over that of the stage's
load), max_iterations (of one increment), max_cuts (how many times an
increment that fails is halved, in the whole stage), line_search (true
or false), and the way a stage is stepped, one of three: steps (that
many equal increments), factors (the load factors, increasing and
ending at 1) or automatic ({desired_iterations, first, largest,
smallest}: each increment sized by the iterations the one before
took). Giving one of the three takes that way. cpu_percent: the share
of the logical processors, 1 to 100, the trials of the strength
reduction may use (it changes no number). regularized (true or false):
a stage with a material of psi < phi that does not converge is solved
again with a viscous term in the return of that material, relaxed with
the load held and closed with the laws without it (spec 011);
regularized_kappa (the term over its threshold of ellipticity, > 0) and
regularized_relaxations (the increments with the load held allowed, >=
1). theta (1/2 to 1; 1, backward Euler, by default): the scheme in time
of a consolidation (spec 019, D4). Without arguments it
changes nothing and returns the settings. In a model whose materials
are all elastic every stage is solved in one step whatever the steps
say: there they do not move the result. ``deciding`` is what the
results will carry.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `tolerance` | `float o None` | `None` |
| `max_iterations` | `int o None` | `None` |
| `max_cuts` | `int o None` | `None` |
| `steps` | `int o None` | `None` |
| `factors` | `list o None` | `None` |
| `automatic` | `dict o None` | `None` |
| `line_search` | `bool o None` | `None` |
| `cpu_percent` | `int o None` | `None` |
| `regularized` | `bool o None` | `None` |
| `regularized_kappa` | `float o None` | `None` |
| `regularized_relaxations` | `int o None` | `None` |
| `theta` | `float o None` | `None` |

### `analysis_run`

Calculate the model in a child process that can be cancelled; it
writes <model>.h5 beside the model's file. ``variant``: the engine,
"rust" (the compiled one) or "reference" (the one in Python, to check
it); the results say which. Returns the job_id (and, with ``wait``
seconds, the job's state when it ends or the wait does), and
``warnings``, those of project_validate: they do not stop it.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `variant` | `str` | `'rust'` |
| `wait` | `float` | `0.0` |

### `job_cancel`

Stop a job: between two stages within the grace (the stages solved
are written, ``cancelled``), or by killing its process tree (the
results file before stays).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `job_id` | `str` | obligatorio |
| `grace_s` | `float o None` | `None` |

### `job_get`

Where a job is: running (with its progress), done (with its summary:
the results' status, the stages written and why it stopped), failed,
cancelled or crashed (with the end of its log).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `job_id` | `str` | obligatorio |
| `wait` | `float` | `0.0` |

### `job_list`

Every job of this workspace, newest last.

### `ssr_area_delete` (edita)

Delete an area of the strength reduction.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `area` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `ssr_area_set` (edita)

Add an area of the strength reduction (without ``area``) or change
one: kind "search" (the elements wholly outside every area are elastic
in the trials) or "exclusion" (those wholly inside one are), and its
vertices ([[x, y], ...], a closed polygon that does not cross itself).
The areas of a model are all of one kind. They do not enter the
mesh.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `area` | `str o None` | `None` |
| `kind` | `str o None` | `None` |
| `vertices` | `list o None` | `None` |

### `ssr_configure` (edita)

Change the strength reduction (SSR) of the model: active (true or
false), the stage it is done on (its id; last_stage true sets it back
to the last), and how the critical factor is searched: mode "search"
(from initial up by step while the trials converge, then halving
between the largest that converges and the smallest that does not,
down to tolerance) or "sweep" (from initial to final by step), f_min
and f_max (the limits of the factor) and max_trials. Without arguments
it changes nothing and returns the settings. ``deciding`` is what the
results will carry.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `active` | `bool o None` | `None` |
| `stage` | `str o None` | `None` |
| `mode` | `str o None` | `None` |
| `initial` | `float o None` | `None` |
| `step` | `float o None` | `None` |
| `tolerance` | `float o None` | `None` |
| `final` | `float o None` | `None` |
| `f_min` | `float o None` | `None` |
| `f_max` | `float o None` | `None` |
| `max_trials` | `int o None` | `None` |
| `last_stage` | `bool` | `False` |

## core

### `project_close`

Close a model, refusing to lose unsaved changes unless told to.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `discard_changes` | `bool` | `False` |

### `project_list`

Every open model.

### `project_new`

Create an empty model and return its project_id. Where no condition
says otherwise, the vertical sides of its external boundary at its least
and greatest x are fixed in x, its horizontal base in x and y, and the
rest, the surface of the ground, is free; with a constant field, all of it
is fixed in x and y (``condition_default``).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `name` | `str` | `''` |
| `analysis` | `str` | `'plane_strain'` |
| `units` | `str` | `'metric_kpa'` |

### `project_open`

Open a .ogrfem2d file, or convert a .ogr of OGR Slip2D or a .dxf
into a new model; return its project_id, what is still unfinished in it
(its problems) and, for a conversion, the report of what it did.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `path` | `str` | obligatorio |

### `project_save`

Write the model to its .ogrfem2d (or to ``path``); another existing
file is never replaced unless ``overwrite``.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `path` | `str o None` | `None` |
| `overwrite` | `bool` | `False` |

### `project_settings` (edita)

Change the kind of analysis, the unit system shown (the values do
not change) or the summary, as one undo step. ``time_unit`` (s, min, h,
d) and ``permeability_unit`` (m/s, cm/s, m/d, ft/s, ft/d): the units of time and of
permeability shown (spec 037, D19); the values are kept in s and m/s.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `analysis` | `str o None` | `None` |
| `units` | `str o None` | `None` |
| `title` | `str o None` | `None` |
| `author` | `str o None` | `None` |
| `date` | `str o None` | `None` |
| `notes` | `str o None` | `None` |
| `time_unit` | `str o None` | `None` |
| `permeability_unit` | `str o None` | `None` |

### `project_summary`

What the model holds, the state of its mesh, and its problems.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |

### `project_validate`

Whether the model can be calculated, and every reason it cannot:
its problems, what its strength reduction cannot reduce, the state of
its mesh, the materials without E or nu; and, when nothing of that
fails, what the start of the calculation itself would refuse (it makes
the engine's model, the flow included, so it takes what that takes).
``warnings``: what does not stop it and should be known before (an E
that the mesh may not resolve); they do not change ``ready``.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |

## dynamic

### `dynamic_boundary_delete` (edita)

Delete a boundary of the dynamic stages, by its index.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `dynamic_boundary` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `dynamic_boundary_set` (edita)

A boundary of the dynamic stages. On a stretch of a boundary, where
it takes the place of the restraints: "absorbing" (lets the waves out,
exactly at a normal incidence, into ground like the one beside it, or
into a medium of its own: medium_cl and medium_ct, the velocities of its
P and S waves in m/s, and medium_weight, kN/m3), "free_field" (a
vertical lateral with the same ground going on beyond it, elastic) or
"tied" (two vertical laterals whose nodes, at the same elevations, move
as one). At a vertex, "node": springs kx and ky (kN/m per metre),
dampers cx and cy (kN s/m per metre) and a mass (t per metre). With
``dynamic_boundary`` (its index), that one is changed instead.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `kind` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `boundary` | `str o None` | `None` |
| `start` | `list o None` | `None` |
| `end` | `list o None` | `None` |
| `vertex` | `list o None` | `None` |
| `medium_cl` | `float o None` | `None` |
| `medium_ct` | `float o None` | `None` |
| `medium_weight` | `float o None` | `None` |
| `kx` | `float` | `0.0` |
| `ky` | `float` | `0.0` |
| `cx` | `float` | `0.0` |
| `cy` | `float` | `0.0` |
| `mass` | `float` | `0.0` |
| `active_stages` | `list o None` | `None` |
| `name` | `str` | `''` |
| `dynamic_boundary` | `int o None` | `None` |

### `dynamic_get`

The dynamic analysis of the model: its settings, its functions of time,
its loads, its boundaries, its history points, the dynamic stages with
their steps, and what is wrong with it.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |

### `dynamic_load_delete` (edita)

Delete a dynamic load, by its index.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `load` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `dynamic_load_set` (edita)

A load of the dynamic stages that follows a function of time, on a
stretch of a boundary or at a vertex: "force" (at a vertex, kN per
metre, by x and y), "traction" (on a stretch, kPa, by x, y and normal,
positive into the ground), "displacement" (m), "velocity" (m/s) or
"acceleration" (m/s2) imposed (by x and y; a component not given is not
imposed; it takes the place of its restraint), "wave_velocity" or
"wave_acceleration", a wave that comes in through an absorbing boundary:
``outcrop`` true, its function is the motion of an outcrop of that
medium; false, the wave that goes up, half of it. ``active_stages``: the
ids of the stages where it acts (every one; a static one ignores it).
With ``load`` (its index), that one is changed instead.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `kind` | `str` | obligatorio |
| `function` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `boundary` | `str o None` | `None` |
| `start` | `list o None` | `None` |
| `end` | `list o None` | `None` |
| `vertex` | `list o None` | `None` |
| `x` | `float o None` | `None` |
| `y` | `float o None` | `None` |
| `normal` | `float` | `0.0` |
| `outcrop` | `bool` | `True` |
| `active_stages` | `list o None` | `None` |
| `name` | `str` | `''` |
| `load` | `int o None` | `None` |

### `dynamic_settings` (edita)

Change the dynamic analysis: time_step (s; no default, the dynamic
stages need it), Newmark's gamma and beta (1/2 and 1/4; stable with 2
beta >= gamma >= 1/2; gamma over 1/2 damps the high frequencies), the
damping of Rayleigh C = alpha M + beta K (damping "coefficients": alpha,
1/s, and beta_k, s; "frequencies": the ratio at f1 and f2, Hz), lumped
(the mass at the nodes; false, the consistent one), gravity (m/s2, what
turns the unit weight into mass, 9.81) and vx0 and vy0 (m/s, the
velocity everything starts with). Without arguments it changes nothing
and returns the settings, the coefficients, the dynamic stages with
their steps and the elements and the steps in the shortest wave of the
harmonic functions.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `time_step` | `float o None` | `None` |
| `beta` | `float o None` | `None` |
| `gamma` | `float o None` | `None` |
| `damping` | `str o None` | `None` |
| `alpha` | `float o None` | `None` |
| `beta_k` | `float o None` | `None` |
| `f1` | `float o None` | `None` |
| `f2` | `float o None` | `None` |
| `ratio` | `float o None` | `None` |
| `lumped` | `bool o None` | `None` |
| `gravity` | `float o None` | `None` |
| `vx0` | `float o None` | `None` |
| `vy0` | `float o None` | `None` |

### `history_get`

The history of a point along the dynamic stages (one after another, or
``stages_of``): the channel "ux", "uy" (m), "vx", "vy" (m/s), "ax", "ay"
(m/s2), "sxx", "syy", "szz", "sxy" (kPa, effective, compression positive)
or "exx", "eyy", "ezz", "gxy" (shortening positive); of a point on a
liner, its "n" (compression positive), "v" (kN/m) and "m" (kN m/m) too;
its times, its values (one of ``every``; None while the liner is not
installed) and the largest with its time.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `index` | `int` | obligatorio |
| `channel` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `stages_of` | `list o None` | `None` |
| `every` | `int` | `1` |
| `allow_invalid` | `bool` | `False` |

### `history_point_add` (edita)

Points whose history the dynamic stages keep at every step
(displacement, velocity, acceleration, stresses and strains; on a liner,
its N, V and M too, spec 042, D21): one at
``at`` [x, y], or ``n`` of them, 2 to 10, from ``start`` to ``end``. They
are given before computing.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `at` | `list o None` | `None` |
| `start` | `list o None` | `None` |
| `end` | `list o None` | `None` |
| `n` | `int o None` | `None` |
| `name` | `str` | `''` |
| `project_id` | `str o None` | `None` |

### `history_point_delete` (edita)

Delete a history point, by its index.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `index` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `history_table`

Write the histories of the dynamic stages as a CSV table, a row per
step: every point and channel, or those given. Another existing file is
not replaced unless ``overwrite``.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `path` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `channels` | `list o None` | `None` |
| `indices` | `list o None` | `None` |
| `overwrite` | `bool` | `False` |
| `allow_invalid` | `bool` | `False` |

### `natural_frequencies`

The ``n`` lowest natural frequencies (Hz) of the model in a stage (the
last one), with their periods and the share of the mass that each mode
moves in x and in y, and the damping ratio of Rayleigh at each: with the
elastic stiffness, the supports of the stage (what moves in it, held) and
the mass of the settings; an absorbing boundary counts as a free one.
They help to choose the two frequencies of the damping.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `stage` | `str o None` | `None` |
| `n` | `int` | `6` |
| `project_id` | `str o None` | `None` |

### `response_spectrum`

The response spectrum of the acceleration ("ax" or "ay") of a history
point: for ``n`` periods up to ``longest`` (s), the largest relative
displacement (m), the largest total acceleration and the
pseudo-acceleration (m/s2) of an oscillator with the damping ratio
``ratio``; with ``path``, written as a CSV table too.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `index` | `int` | obligatorio |
| `channel` | `str` | `'ax'` |
| `ratio` | `float` | `0.05` |
| `longest` | `float` | `4.0` |
| `n` | `int` | `200` |
| `project_id` | `str o None` | `None` |
| `path` | `str o None` | `None` |
| `overwrite` | `bool` | `False` |
| `allow_invalid` | `bool` | `False` |

### `stage_dynamic` (edita)

Make a stage dynamic, or static: a dynamic one lasts from the time of
the dynamic stage before (0 for the first) to ``time`` (s), and the
functions of time follow that clock. What it changes against the stage
before acts at once; a support it lets go leaves its reaction. A static
stage cannot follow a dynamic one.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `stage` | `str` | obligatorio |
| `dynamic` | `bool` | `True` |
| `time` | `float o None` | `None` |
| `project_id` | `str o None` | `None` |

### `time_function_delete` (edita)

Delete a function of time; refused while a dynamic load follows it.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `function` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `time_function_import` (edita)

Read a record into a function of time of kind "table": a text file
with pairs of time (s) and value, or with one value per line every ``dt``
seconds; what is not a number is skipped. ``quantity`` and ``unit``:
"acceleration" in "g", "m/s2" or "cm/s2"; "velocity" in "m/s" or "cm/s";
"displacement" in "m", "cm" or "mm"; it is kept in m and s. The answer
says what is irregular in it: an interval that changes, a start that is
not nought, a velocity left at its end.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `path` | `str` | obligatorio |
| `quantity` | `str` | `'acceleration'` |
| `unit` | `str` | `'g'` |
| `dt` | `float o None` | `None` |
| `function` | `str o None` | `None` |
| `name` | `str o None` | `None` |
| `project_id` | `str o None` | `None` |

### `time_function_set` (edita)

Add a function of time (without ``function``, or with a new id), or
change the one with that id. Kind "table": points [[t, value], ...],
straight between them, the first at t = 0; after the last, a force and a
displacement keep their value, a velocity and an acceleration are
nought. Kind "harmonic": amplitude sin(2 pi frequency (t - delay) +
phase), frequency in Hz, phase in degrees, nought before the delay (s),
for ``cycles`` cycles (0, without end; 0.5, a pulse). The load that
follows it multiplies it by its components.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `function` | `str o None` | `None` |
| `project_id` | `str o None` | `None` |
| `name` | `str o None` | `None` |
| `kind` | `str o None` | `None` |
| `points` | `list o None` | `None` |
| `amplitude` | `float o None` | `None` |
| `frequency` | `float o None` | `None` |
| `phase` | `float o None` | `None` |
| `delay` | `float o None` | `None` |
| `cycles` | `float o None` | `None` |

## history

### `project_history` (edita)

List, undo or redo edits.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `action` | `str` | `'list'` |
| `steps` | `int` | `1` |

## loads

### `load_delete` (edita)

Delete a load, by its index (project_summary counts them).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `load` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `load_set` (edita)

A distributed load on a stretch of a boundary (kPa, from magnitude to
magnitude_end; normal by default, positive into the ground) or a point
load at a vertex (kN per metre out of plane; vertical by default), with
factor 1 in every stage; with ``load`` (its index), that one is changed.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `kind` | `str` | obligatorio |
| `magnitude` | `float` | obligatorio |
| `project_id` | `str o None` | `None` |
| `boundary` | `str o None` | `None` |
| `start` | `list o None` | `None` |
| `end` | `list o None` | `None` |
| `vertex` | `list o None` | `None` |
| `magnitude_end` | `float o None` | `None` |
| `orientation` | `str o None` | `None` |
| `angle` | `float` | `0.0` |
| `name` | `str` | `''` |
| `load` | `int o None` | `None` |

### `load_stage` (edita)

The factor of a load from ``stage`` on (or in it only): the total
there is factor x magnitude, 0 takes it off.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `load` | `int` | obligatorio |
| `stage` | `str` | obligatorio |
| `factor` | `float` | obligatorio |
| `project_id` | `str o None` | `None` |
| `this_stage_only` | `bool` | `False` |

## mesh

### `mesh_collect` (edita)

Put in the model the mesh a job of ``mesh_generate`` made, as one step
to undo; refused if the job is not done, or if the model changed while
it ran (mesh again).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `job_id` | `str` | obligatorio |

### `mesh_discretize`

The first step of meshing: the nodes every segment of the geometry
will have, with the settings of now, without changing the model.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |

### `mesh_generate` (edita)

Mesh the geometry with its settings, and keep the mesh with the
model; what decided it (the notes of the mesher) and its warnings. With
``background``, in a child process that can be cancelled (job_cancel):
it returns the job_id, and ``mesh_collect`` puts the mesh in the model
when the job is done.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `background` | `bool` | `False` |
| `wait` | `float` | `0.0` |

### `mesh_reset` (edita)

Take the mesh away from the model.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |

### `mesh_settings` (edita)

Change the settings of the mesher (spec 003): kind (graded, uniform
or mapped: regions of four sides by blending functions, spec 021),
nodes_per_element (3 or 6; with mapped also 4 or 8, quadrilaterals),
quality_bound (B), boundary_nodes (graded: nodes on the excavations, or
on the external without any), max_size, size (uniform and mapped) or
elements (uniform), windows ([{polygon, size}]), integration (of the
8-node quadrilaterals, spec 038: reduced, Gauss 2 x 2, or full, 3 x 3).
``clear`` lists the settings to set back to none.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `kind` | `str o None` | `None` |
| `nodes_per_element` | `int o None` | `None` |
| `quality_bound` | `float o None` | `None` |
| `boundary_nodes` | `int o None` | `None` |
| `max_size` | `float o None` | `None` |
| `size` | `float o None` | `None` |
| `elements` | `int o None` | `None` |
| `windows` | `list o None` | `None` |
| `clear` | `list o None` | `None` |
| `integration` | `str o None` | `None` |

## model

### `annotation_delete` (edita)

Delete an annotation, by its index.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `annotation` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `annotation_set` (edita)

Add an annotation (``kind``: text, arrow, line, dimension or
material_table; its ``points``, [[x, y], ...]: one for a text and the
table of the materials, two for the others; ``text``, ``colour``
#rrggbb and ``size`` of its text in points) or change one
(``annotation``, its index). Annotations take no part in the analysis:
a result is not made old by one.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `kind` | `str o None` | `None` |
| `points` | `list o None` | `None` |
| `text` | `str o None` | `None` |
| `colour` | `str o None` | `None` |
| `size` | `float o None` | `None` |
| `annotation` | `int o None` | `None` |

### `bolt_add` (edita)

Put a bolt of ``property`` from ``head`` to ``tail`` (points [x, y];
the head is where it is put in, its plate, and the pull of a pull-out
test; spec 014, D2). Installed from stage ``install`` (the first by
default) and, with ``remove``, taken out from that stage on (D8).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `property` | `str` | obligatorio |
| `head` | `list` | obligatorio |
| `tail` | `list` | obligatorio |
| `project_id` | `str o None` | `None` |
| `name` | `str` | `''` |
| `install` | `str o None` | `None` |
| `remove` | `str o None` | `None` |

### `bolt_delete` (edita)

Delete a bolt, by its index.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `bolt` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `bolt_edit` (edita)

Change a bolt, by its index (project_summary counts them): its
property, name, head and tail; the stage it is installed in and the one
it is taken out in (null: never), without deleting it (spec 014, D8);
``pull``, a pull-out force on its head (kN, out of the ground; a bolt
with an interface and no plate, D9), factor 1 in every stage, and
``pull_stage`` with ``pull_factor``: its factor from that stage on.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `bolt` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |
| `property` | `str o None` | `None` |
| `name` | `str o None` | `None` |
| `head` | `list o None` | `None` |
| `tail` | `list o None` | `None` |
| `install` | `str o None` | `None` |
| `remove` | `any` | `'unchanged'` |
| `pull` | `float o None` | `None` |
| `pull_stage` | `str o None` | `None` |
| `pull_factor` | `float o None` | `None` |

### `bolt_pattern_add` (edita)

Put a row of bolts of ``property`` along a stretch of a boundary (or
all of it; spec 014, D7): heads every ``spacing`` (m) along it from its
start, the last within it, or round a whole closed boundary short of
the start (no bolt twice); each ``length`` (m) long; ``orientation``
normal (to its segment; at a vertex inside the stretch, the bisector of
the two normals; on an arc, radial), radial (from ``point_from``) or
angle (``angle`` degrees from the horizontal); into the ground of the
stage it is installed in, or the other way with ``flip`` true. They
share a pattern id (``bolt_ungroup`` undoes it).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `property` | `str` | obligatorio |
| `boundary` | `str` | obligatorio |
| `spacing` | `float` | obligatorio |
| `length` | `float` | obligatorio |
| `project_id` | `str o None` | `None` |
| `start` | `list o None` | `None` |
| `end` | `list o None` | `None` |
| `orientation` | `str` | `'normal'` |
| `point_from` | `list o None` | `None` |
| `angle` | `float` | `0.0` |
| `flip` | `bool o None` | `None` |
| `install` | `str o None` | `None` |
| `remove` | `str o None` | `None` |

### `bolt_property_delete` (edita)

Delete a bolt property no bolt has.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `property` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `bolt_property_set` (edita)

Create a bolt property (without ``property``) or change one (spec
014): name, colour, kind (end_anchored: a spring between its two ends,
also a strut; fully_bonded: bonded to the ground along it, the default;
interface: with the stiffness and the strength of its bond, a friction
bolt or a soil nail; tieback: a free length from its head and a bonded
one at its end) and ``values``, an object with any of: E (kPa),
diameter (m) or area (m2), capacity and residual (kN, in tension, both
or null for both: elastic), spacing (m, out of the plane: the engine
works per metre), bond_stiffness (kN per m of bolt and per m of slip)
and bond_strength (kN/m, null: elastic), plate (true: the head moves with
the ground), bonded_length (m, null: bonded_percent of the length),
(a diameter given takes the area's place, and the other way round),
bonded_percent, pretension (kN) and constant_force (true: in its stage
of installation the pretension is a force, then a bar from it). The
defaults are those of the program of reference: E 2e8 kPa, 19 mm, 100 kN
and 0, 1 m, plate, 20 %, a constant force.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `property` | `str o None` | `None` |
| `name` | `str o None` | `None` |
| `color` | `str o None` | `None` |
| `kind` | `str o None` | `None` |
| `values` | `dict o None` | `None` |

### `bolt_ungroup` (edita)

The bolts of a pattern on their own (spec 014, D7).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `pattern` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `boundary_add` (edita)

Draw a boundary (external, material, excavation, stage or
tension_crack: an open line with x strictly monotonic whose zone above has
no tension, spec 020, D2) through ``points_xy``; ``arcs`` gives the centre of the segments that are arcs
([{"segment": k, "centre": [x, y]}]). Its cuts with the others become
vertices of both, unless cut is false.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `type` | `str` | obligatorio |
| `points_xy` | `list` | obligatorio |
| `project_id` | `str o None` | `None` |
| `name` | `str` | `''` |
| `closed` | `bool o None` | `None` |
| `arcs` | `list o None` | `None` |
| `boundary` | `str o None` | `None` |
| `cut` | `bool` | `True` |

### `boundary_circle` (edita)

Draw a circle as four arcs, by its centre and its radius or a point
it goes through.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `type` | `str` | obligatorio |
| `centre` | `list` | obligatorio |
| `project_id` | `str o None` | `None` |
| `radius` | `float o None` | `None` |
| `through` | `list o None` | `None` |
| `name` | `str` | `''` |
| `boundary` | `str o None` | `None` |
| `cut` | `bool` | `True` |

### `boundary_edit` (edita)

Edit or delete a boundary: delete, rename, change_type, set_closed,
translate, move_vertex (point_xy to to_xy, in every boundary that has
it), insert_vertex (point_xy on segment), delete_vertex (index),
set_arc (segment, centre or null), set_divisions (segment, divisions
or null, and growth: how many times each division is longer than the one
before, from the segment's first vertex; 1, equal); and (spec 037, D10) rotate (angle in degrees about centre),
scale (sx, and sy or sx, about centre), copy (moved by dx, dy: its id
in ``copy``), set_vertices (vertices_xy). ``boundary``: an id, or for
delete, translate, rotate, scale and copy a list of them (spec 040,
D26): all of them or none, one step to undo (the copies' ids in
``copies``).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `boundary` | `any` | obligatorio |
| `op` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `name` | `str o None` | `None` |
| `new_type` | `str o None` | `None` |
| `closed` | `bool o None` | `None` |
| `dx` | `float` | `0.0` |
| `dy` | `float` | `0.0` |
| `point_xy` | `list o None` | `None` |
| `to_xy` | `list o None` | `None` |
| `index` | `int o None` | `None` |
| `segment` | `int o None` | `None` |
| `centre` | `any` | `None` |
| `divisions` | `int o None` | `None` |
| `with_dependents` | `bool` | `False` |
| `cut` | `bool` | `True` |
| `angle` | `float o None` | `None` |
| `sx` | `float o None` | `None` |
| `sy` | `float o None` | `None` |
| `vertices_xy` | `list o None` | `None` |
| `growth` | `float` | `1.0` |

### `condition_default` (edita)

The condition of the external boundary where nothing else is said: x,
y, xy, free or infinite on every side; or sides_base, its vertical sides
at the least and greatest x fixed in x, its horizontal base in x and y and
the rest free (spec 042, D2), what a new model has.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `kind` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `condition_delete` (edita)

Delete a condition, by its index (project_summary counts them).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `condition` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `condition_set` (edita)

A restraint (x, y, xy), a release (free) or an imposed displacement
(displacement: ux and/or uy in m) on a stretch of a boundary or at a
vertex, in every stage; or a spring to the ground (spring: kx and/or ky
in kN/m per metre out of the plane, of the whole ring in axisymmetry) at
a vertex, with no force when it is installed (condition_stage says in
which stages it is; link_forces gives its force: spec 042, D14). With
``condition`` (its index), that one is changed instead.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `kind` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `boundary` | `str o None` | `None` |
| `start` | `list o None` | `None` |
| `end` | `list o None` | `None` |
| `vertex` | `list o None` | `None` |
| `ux` | `float o None` | `None` |
| `uy` | `float o None` | `None` |
| `name` | `str` | `''` |
| `condition` | `int o None` | `None` |
| `kx` | `float` | `0.0` |
| `ky` | `float` | `0.0` |

### `condition_stage` (edita)

A restraint active or not (a spring, installed or not) from ``stage`` on (or in it only); the
factor of an imposed displacement there (null: it does not act).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `condition` | `int` | obligatorio |
| `stage` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `active` | `bool o None` | `None` |
| `factor` | `any` | `'unchanged'` |
| `this_stage_only` | `bool` | `False` |

### `external_around` (edita)

Draw the external boundary as a rectangle around what is drawn, at
the four margins given (m). None has a default: how far the external
boundary is changes the result, and it is the engineer's to say (spec
042, D12).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `left` | `float` | obligatorio |
| `right` | `float` | obligatorio |
| `bottom` | `float` | obligatorio |
| `top` | `float` | obligatorio |
| `project_id` | `str o None` | `None` |
| `cut` | `bool` | `True` |

### `field_set` (edita)

The field stress, compression positive (kPa): constant (sigma_1,
sigma_3, sigma_z, angle of sigma_1 from x in degrees), gravity
(surface, strata [{bottom, unit_weight, k, kz}] from the top down), or
gravity_surface: the weight of the soil column of each point up to the
real ground, with K and Kz of each material (material_set k, kz) on the
effective stress (spec 010, D6).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `kind` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `sigma_1` | `float` | `0.0` |
| `sigma_3` | `float` | `0.0` |
| `sigma_z` | `float` | `0.0` |
| `angle` | `float` | `0.0` |
| `surface` | `float o None` | `None` |
| `strata` | `list o None` | `None` |

### `infinite_pole_set` (edita)

The pole of the infinite boundary (spec 016, D2): the point [x, y]
the infinite elements go out from; none, the centroid of the external
boundary (it goes with the result, rule 12). The infinite boundary
itself is a condition (kind infinite) or the default one.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `pole` | `list o None` | `None` |
| `project_id` | `str o None` | `None` |

### `interface_add` (edita)

Put a structural interface along the polyline ``vertices`` ([[x, y],
...]; a ring when ``closed``; spec 016, D4): a liner of the liner
property ``liner`` (a geosynthetic too) with the joint property of its
plus face, on its left, and of its minus face ("" for none: the liner
rides on that face). Cut with the boundaries it crosses, as a joint; it
does not part the regions. Installed from stage ``install`` (the first
by default) to the last: it is not taken out.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `liner` | `str` | obligatorio |
| `vertices` | `list` | obligatorio |
| `project_id` | `str o None` | `None` |
| `joint_plus` | `str` | `''` |
| `joint_minus` | `str` | `''` |
| `closed` | `bool` | `False` |
| `open_start` | `bool` | `False` |
| `open_end` | `bool` | `False` |
| `install` | `str o None` | `None` |
| `name` | `str` | `''` |

### `interface_delete` (edita)

Delete an interface, by its index, and its line.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `interface` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `interface_edit` (edita)

Change an interface, by its index: its liner, the joint of each face
("" for none), its ends, the stage it is installed in, its name.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `interface` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |
| `liner` | `str o None` | `None` |
| `joint_plus` | `str o None` | `None` |
| `joint_minus` | `str o None` | `None` |
| `open_start` | `bool o None` | `None` |
| `open_end` | `bool o None` | `None` |
| `install` | `str o None` | `None` |
| `name` | `str o None` | `None` |

### `joint_add` (edita)

Put a joint of ``property`` along the polyline ``vertices`` ([[x, y],
...]; spec 015): cut with the boundaries it crosses, as any boundary,
and trimmed at the external one; its plus face on its left; its ends
closed (its two faces one node there) or open (they part, where it
reaches a free boundary or another joint); not given, an end is open
where it reaches the external boundary and closed elsewhere (spec 042,
D5); installed from stage
``install`` (the first by default) and slipping from ``slip`` (from its
installation by default; elastic before). With ``xfem`` the mesh does not
follow it: it cuts the elements (spec 031); its ends are then what the
geometry gives.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `property` | `str` | obligatorio |
| `vertices` | `list` | obligatorio |
| `project_id` | `str o None` | `None` |
| `open_start` | `bool o None` | `None` |
| `open_end` | `bool o None` | `None` |
| `install` | `str o None` | `None` |
| `slip` | `str o None` | `None` |
| `name` | `str` | `''` |
| `xfem` | `bool` | `False` |

### `joint_delete` (edita)

Delete a joint, by its index, and its boundary.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `joint` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `joint_edit` (edita)

Change a joint, by its index (project_summary counts them): its
property, its ends, the stage it is installed in and the one it slips
from (spec 015, D7), and whether the mesh follows it or it cuts the
elements (``xfem``, spec 031).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `joint` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |
| `property` | `str o None` | `None` |
| `open_start` | `bool o None` | `None` |
| `open_end` | `bool o None` | `None` |
| `install` | `str o None` | `None` |
| `slip` | `str o None` | `None` |
| `xfem` | `bool o None` | `None` |

### `joint_network_add` (edita)

Put a family of parallel joints of ``property`` inside the closed
boundary ``region`` (spec 015, D10): at ``angle`` degrees from the
horizontal, ``spacing`` (m) apart, one through ``origin`` ([x, y]); of
infinite length (cut by the boundary) or ``length`` (m) with ``bridge``
(m) between two of one line and the lines shifted by ``shift`` (a
fraction of length + bridge). With no randomness: the same data, the
same network. Its joints share its id (``joint_ungroup`` undoes it);
their ends, without ``open_ends``, are open where they reach the external
boundary and closed elsewhere (spec 042, D5).
With ``xfem`` its joints cut the elements (spec 031).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `property` | `str` | obligatorio |
| `region` | `str` | obligatorio |
| `angle` | `float` | obligatorio |
| `spacing` | `float` | obligatorio |
| `project_id` | `str o None` | `None` |
| `origin` | `list o None` | `None` |
| `length` | `float o None` | `None` |
| `bridge` | `float` | `0.0` |
| `shift` | `float` | `0.0` |
| `open_ends` | `bool o None` | `None` |
| `install` | `str o None` | `None` |
| `slip` | `str o None` | `None` |
| `xfem` | `bool` | `False` |

### `joint_network_delete` (edita)

Delete a network and its joints.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `network` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `joint_network_edit` (edita)

Change a network (``values``: angle, spacing, origin, length, bridge,
shift, open_ends, property, xfem) and make its joints again.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `network` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `values` | `dict o None` | `None` |

### `joint_property_delete` (edita)

Delete a joint property no joint and no network has.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `property` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `joint_property_set` (edita)

Create a joint property (without ``property``) or change one (spec
015): name, colour, criterion (elastic, the default; mohr_coulomb;
barton_bandis) and ``values``, an object with any of: kn and ks (kPa/m),
cohesion and tension (kPa), phi and psi (degrees), residual (true: the
residual c, phi and tension after its peak; in Barton-Bandis, JRC = 0),
residual_cohesion, residual_phi, residual_tension, jrc, jcs (kPa), phi_r
and max_angle (degrees, 70 by default: Barton and Choubey 1977), ssr
(true: the strength reduction reduces it, the default). The defaults are
those of the program of reference: kn 1e8 and ks 1e7 kPa/m, phi 35, JRC
9, JCS 90000 kPa, phi_r 28. max_closure (m; null, the default: kn
constant): the largest closure of Bandis, and kn is then the stiffness
with no stress (spec 042, D16). The heat (spec 035, D3): insulation ("none",
the default: the joint does not insulate; "perfect": no heat crosses it;
"conductance": it crosses through conductance, W/m2/C, no default), in
the stages the joint is installed.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `property` | `str o None` | `None` |
| `name` | `str o None` | `None` |
| `color` | `str o None` | `None` |
| `criterion` | `str o None` | `None` |
| `values` | `dict o None` | `None` |

### `joint_shear_run`

The direct shear of a joint property (spec 042, D18): it is first
loaded to the normal stress ``sigma0`` (kPa, compression positive) with
no shear; then ``legs``, a list of {"normal": "stress" or "opening",
"normal_value", "shear", "steps"}: the total of the normal stress (kPa)
or of the opening d_n (m, positive when it opens: constant volume), and
of the slide d_s (m). ``level`` point (the law alone), element (two
blocks with the joint between them) or both; ``element`` T3 or T6. The
answer: sigma_n, tau, d_n, d_s, the plastic slip, the state (elastic,
slipping, open) and whether it is on its residual, step by step, and with
both levels their largest relative difference and whether the bench is
good (<= 1e-8). ``path``: also as a CSV table in the model's units.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `property` | `str` | obligatorio |
| `sigma0` | `float` | obligatorio |
| `legs` | `list` | obligatorio |
| `project_id` | `str o None` | `None` |
| `level` | `str` | `'both'` |
| `element` | `str` | `'T6'` |
| `path` | `str o None` | `None` |
| `overwrite` | `bool` | `False` |

### `joint_ungroup` (edita)

The joints of a network on their own (spec 015, D10).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `network` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `laboratory_run`

A laboratory test of a homogeneous state on ``material`` (spec 022):
``analysis`` axisymmetric (the triaxial specimen, sigma_theta = sigma_r)
or plane_strain (eps_z = 0); ``sigma0`` the initial isotropic stress
(kPa, compression positive); ``legs`` a list of {"lateral": "stress" or
"strain", "lateral_value", "axial", "axial_value", "steps"}, TOTAL
targets (kPa compression positive, strains shortening positive), or of
{"preset": triaxial_compression, triaxial_extension, constant_volume,
oedometer, uniaxial or pq, "target", "steps"} (the axial strain, the
axial stress of the oedometer or q of pq at p = sigma0); ``level``
point, element or both; ``element`` T3, T6, Q4 or Q8 (a 2 x 2 mesh) of
the specimen. The answer: the quantities of every step of each level
(p, q, the deviator sigma_a - sigma_r, eps_v, eps_q, sigma1/sigma3...)
and, with both levels, their largest relative difference and whether
the bench is good (<= 1e-8). ``path``: the steps also as a CSV table,
in the units the model shows. ``shear`` (spec 025, D17): held (gamma =
0, by default) or free (tau = 0 with gamma free, in plane strain with the
lateral direction by stress: the test of a law that couples the shear,
the inclined planes of a jointed rock); ``gamma``, the shear strain of
every step.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `material` | `str` | obligatorio |
| `legs` | `list` | obligatorio |
| `project_id` | `str o None` | `None` |
| `analysis` | `str` | `'axisymmetric'` |
| `sigma0` | `float` | `100.0` |
| `level` | `str` | `'both'` |
| `element` | `str` | `'T6'` |
| `path` | `str o None` | `None` |
| `overwrite` | `bool` | `False` |
| `shear` | `str` | `'held'` |

### `liner_add` (edita)

Put a liner of ``property`` on a stretch of a boundary (or all of it):
its beams share the nodes of the mesh there (spec 013, D3), from its
start to its end (the direction of its signs, D2: M positive pulls the
face on its right). Installed from stage ``install`` (the first by
default) and, with ``remove``, taken out from that stage on (D9);
``hinges``, vertices inside the stretch where the moment is nought (D7);
``fixed_start`` and ``fixed_end``: the rotation of each end held.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `property` | `str` | obligatorio |
| `boundary` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `start` | `list o None` | `None` |
| `end` | `list o None` | `None` |
| `name` | `str` | `''` |
| `install` | `str o None` | `None` |
| `remove` | `str o None` | `None` |
| `hinges` | `list o None` | `None` |
| `fixed_start` | `bool` | `False` |
| `fixed_end` | `bool` | `False` |

### `liner_delete` (edita)

Delete a liner, by its index.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `liner` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `liner_edit` (edita)

Change a liner, by its index (project_summary counts them): its
property, name, the stage it is installed in and the one it is taken
out in (null: never), without deleting it (spec 013, D9); its hinges and
whether the rotation of each end is held; with ``boundary`` (and
``start``, ``end``), its stretch.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `liner` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |
| `property` | `str o None` | `None` |
| `name` | `str o None` | `None` |
| `install` | `str o None` | `None` |
| `remove` | `any` | `'unchanged'` |
| `hinges` | `list o None` | `None` |
| `fixed_start` | `bool o None` | `None` |
| `fixed_end` | `bool o None` | `None` |
| `boundary` | `str o None` | `None` |
| `start` | `list o None` | `None` |
| `end` | `list o None` | `None` |

### `liner_property_delete` (edita)

Delete a liner property no liner has.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `property` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `liner_property_set` (edita)

Create a liner property (without ``property``) or change one (spec
013): name, colour, the formulation of its beams (euler_bernoulli, the
default, or timoshenko), the layers of its plastic components (100 by
default), and its components: a list of objects with E and nu (kPa), a
thickness (m) or an area (m2/m) and an inertia (m4/m), tension and
compression (kPa, both or neither: elastic) and unit_weight (kN/m3). In
plane strain the modulus of a component is E / (1 - nu^2), per metre.
A geosynthetic (formulation geosynthetic, spec 016, D5): no bending,
tension only; its tensile_stiffness J (kN/m, no default), its
tensile_strength (kN/m; none: elastic) and its tensile_residual. The
expansion (spec 030): the linear thermal expansion alpha of its beams
(1/C, 0: none); with the thermal analysis every component stretches
(1 + nu) alpha dT (a geosynthetic has none).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `property` | `str o None` | `None` |
| `name` | `str o None` | `None` |
| `color` | `str o None` | `None` |
| `formulation` | `str o None` | `None` |
| `layers` | `int o None` | `None` |
| `components` | `list o None` | `None` |
| `tensile_stiffness` | `float o None` | `None` |
| `tensile_strength` | `float o None` | `None` |
| `tensile_residual` | `float o None` | `None` |
| `expansion` | `float o None` | `None` |

### `material_assign` (edita)

The region that holds (x, y) takes ``material``: in every stage
without ``stage``; from ``stage`` on, or in it only (spec 012, D3: the
stresses stay, the state variables go back to nought).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `material` | `str` | obligatorio |
| `x` | `float` | obligatorio |
| `y` | `float` | obligatorio |
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `this_stage_only` | `bool` | `False` |

### `material_delete` (edita)

Delete a material no region has.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `material` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `material_duplicate` (edita)

A copy of a material with every property, a new id and ``name`` (by
default the original's with " (copy)"); no region takes it until it is
assigned (spec 037, D19).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `material` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `name` | `str o None` | `None` |

### `material_set` (edita)

Create a material (without ``material``) or change one: name, E and
nu (kPa; none until given), unit weight (kN/m3), initial loading
(field_stress, field_stress_and_body_force, body_force, none), colour;
and its law (spec 008, D15): elastic, mohr_coulomb (cohesion kPa, phi,
psi degrees; tension kPa, none = no limit; residual_cohesion,
residual_phi, residual_tension), drucker_prager (cohesion, phi, psi;
fit plane_strain, outer or inner) or hoek_brown (sigma_ci kPa; mb, s, a
or gsi, mi, disturbance; mg; residual_mb, residual_s, residual_a or
residual_gsi; tension kPa, a cut-off sigma_1 <= tension, none = the
criterion's own, s sigma_ci / mb, spec 042, D31). ``clear``: parameters to set back to none. ``ssr``:
whether the strength reduction reduces it (true by default; an elastic
material is never reduced; Hoek-Brown cannot be, spec 009, D9).
sat_unit_weight (kN/m3) and use_sat_unit_weight: the unit weight below a
water table, used only if asked (spec 010, D5); k and kz: K and Kz of the
gravitational field with the real surface (spec 010, D6). Its water is
hydraulic_set's. power_curve (spec 020, D8, D9): tau = pc_a (sigma_n +
pc_d)^pc_b (kPa; 1/2 < pc_b <= 1), and pc_dilation, the dilatancy ratio r
(psi = r phi of the tangent, 0 to 1, 0 by default). ``variations`` (spec
020, D13): [{"parameter": "E" or "cohesion", "reference": "datum",
"layer_top" or "slope_distance" (the depth is the shortest distance to the
ground surface, spec 042, D32), "datum": elevation (datum only), "rate":
per metre of depth, "cutoff": a maximum (a minimum if the rate is
negative) or none}], the material's value at the reference; or
{"parameter", "reference": "table", "table": [[elevation, value], ...]},
growing elevations, linear between them and constant outside, which does
not use the material's own value; [] takes them away. anisotropic
(spec 022, D2-D8): elastic with no E and nu (they are cleared when the
law is set); aniso_kind transverse (e1, e2, nu12, nu13, g12; plane of
isotropy 1-3) or orthotropic (also e3, nu23), kPa, nu_ij = -eps_j/eps_i
under a stress along i; aniso_angle, degrees from x to axis 1,
anticlockwise (0 by default); axis 3 is out of the plane. duncan_chang
(spec 022, part F): the hyperbolic law of Duncan and Chang (1970) with
no E (it is cleared when the law is set): cohesion and phi (degrees) of
its strength, dc_k and dc_kur (the modulus numbers of primary loading and
of unloading-reloading), dc_n (exponent), dc_rf (failure ratio, 0 to 1),
dc_ef (kPa, the modulus past failure and with sigma_3 <= 0), dc_pa (kPa,
101.325 by default); dc_poisson constant (nu, the material's) or bulk
(dc_kb, dc_m: B = Kb pa (sigma_3/pa)^m, Duncan et al. 1980; nu is
cleared); dc_dphi (degrees, 0 by default), what phi falls for ten times
the confining pressure, phi then the one at pa, only with cohesion 0
(Duncan et al. 1980, Eq. 12). cam_clay (spec 023): modified Cam-Clay with no E (it is cleared
when the law is set): cc_m (M, the slope of the critical state line),
cc_lambda and cc_kappa (the slopes of the virgin and swelling lines in
v - ln p'), cc_n (N, the specific volume of the virgin line at p' =
cc_pref, kPa, 1 by default); cc_shear g (cc_g, kPa, constant), nu (the
material's nu, constant) or ratio (cc_g_ratio, G / p_c, G following the
size of the yield surface); cc_initial ocr (cc_ocr = p_c/p' at each point)
or pc (cc_pc, the preconsolidation pressure, kPa). Setting the law or the
form g or ratio clears nu; each form clears the value of the others; each initial surface clears
the other's value. strain_hardening (spec 024): the hardening-softening
Mohr-Coulomb of Vermeer and de Borst (1984), with E and nu; sh_psi, the
limit dilatancy (degrees); sh_hardening source (sh_phi, the limit
friction in degrees, sh_c, the intact cohesion in kPa, sh_ef and, for the
softening of the cohesion, sh_ec) or table (sh_table, 1 to 50 rows
[kappa, phi in degrees, c in kPa], kappa from 0 and growing);
sh_dilatancy rowe or no_contraction. The hardening by a table clears
sh_phi, sh_c, sh_ef and sh_ec; the source's clears the table.
hardening_soil (spec 026): Hardening Soil (Schanz 1998; Benz 2007) with no
E (it is cleared when the law is set) and nu its nu_ur; cohesion, phi
and psi of its failure; hs_e50, hs_eoed and hs_eur (kPa, E_50^ref,
E_oed^ref and E_ur^ref at p_ref), hs_m (the power), hs_pref (kPa, 100 by
default), hs_rf (R_f, 0.9), hs_k0 (K_0^nc, 1 - sin phi until given),
hs_tension (kPa, 0), hs_ocr (1), hs_smin (kPa, p_ref/100 until given);
hs_internal calibrated (E_i^ref, alpha and K_s/K_c calibrated from
hs_e50, hs_eoed and K_0^nc; it clears hs_ei, hs_alpha, hs_kskc) or given
(hs_ei kPa, hs_alpha, hs_kskc; it clears hs_e50, hs_eoed, hs_k0).
``families`` (spec 025, D20): the planes of weakness of a jointed rock,
up to three [{"inclination": degrees from x to the trace of the planes,
anticlockwise, "property": the id of a Mohr-Coulomb or Barton-Bandis
joint property}], with the law elastic, mohr_coulomb or hoek_brown as
its matrix, in plane strain; [] takes them away (kn and ks of the
property do not act: strength only).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `material` | `str o None` | `None` |
| `name` | `str o None` | `None` |
| `E` | `float o None` | `None` |
| `nu` | `float o None` | `None` |
| `unit_weight` | `float o None` | `None` |
| `initial_loading` | `str o None` | `None` |
| `color` | `str o None` | `None` |
| `law` | `str o None` | `None` |
| `cohesion` | `float o None` | `None` |
| `phi` | `float o None` | `None` |
| `psi` | `float o None` | `None` |
| `tension` | `float o None` | `None` |
| `residual_cohesion` | `float o None` | `None` |
| `residual_phi` | `float o None` | `None` |
| `residual_tension` | `float o None` | `None` |
| `fit` | `str o None` | `None` |
| `sigma_ci` | `float o None` | `None` |
| `mb` | `float o None` | `None` |
| `s` | `float o None` | `None` |
| `a` | `float o None` | `None` |
| `gsi` | `float o None` | `None` |
| `mi` | `float o None` | `None` |
| `disturbance` | `float o None` | `None` |
| `mg` | `float o None` | `None` |
| `residual_mb` | `float o None` | `None` |
| `residual_s` | `float o None` | `None` |
| `residual_a` | `float o None` | `None` |
| `residual_gsi` | `float o None` | `None` |
| `clear` | `list o None` | `None` |
| `ssr` | `bool o None` | `None` |
| `sat_unit_weight` | `float o None` | `None` |
| `use_sat_unit_weight` | `bool o None` | `None` |
| `k` | `float o None` | `None` |
| `kz` | `float o None` | `None` |
| `pc_a` | `float o None` | `None` |
| `pc_b` | `float o None` | `None` |
| `pc_d` | `float o None` | `None` |
| `pc_dilation` | `float o None` | `None` |
| `variations` | `list o None` | `None` |
| `aniso_kind` | `str o None` | `None` |
| `e1` | `float o None` | `None` |
| `e2` | `float o None` | `None` |
| `e3` | `float o None` | `None` |
| `nu12` | `float o None` | `None` |
| `nu13` | `float o None` | `None` |
| `nu23` | `float o None` | `None` |
| `g12` | `float o None` | `None` |
| `aniso_angle` | `float o None` | `None` |
| `dc_k` | `float o None` | `None` |
| `dc_kur` | `float o None` | `None` |
| `dc_n` | `float o None` | `None` |
| `dc_rf` | `float o None` | `None` |
| `dc_ef` | `float o None` | `None` |
| `dc_pa` | `float o None` | `None` |
| `dc_poisson` | `str o None` | `None` |
| `dc_kb` | `float o None` | `None` |
| `dc_m` | `float o None` | `None` |
| `dc_dphi` | `float o None` | `None` |
| `cc_m` | `float o None` | `None` |
| `cc_lambda` | `float o None` | `None` |
| `cc_kappa` | `float o None` | `None` |
| `cc_n` | `float o None` | `None` |
| `cc_pref` | `float o None` | `None` |
| `cc_shear` | `str o None` | `None` |
| `cc_g` | `float o None` | `None` |
| `cc_g_ratio` | `float o None` | `None` |
| `cc_initial` | `str o None` | `None` |
| `cc_ocr` | `float o None` | `None` |
| `cc_pc` | `float o None` | `None` |
| `sh_hardening` | `str o None` | `None` |
| `sh_phi` | `float o None` | `None` |
| `sh_psi` | `float o None` | `None` |
| `sh_c` | `float o None` | `None` |
| `sh_ef` | `float o None` | `None` |
| `sh_ec` | `float o None` | `None` |
| `sh_table` | `list o None` | `None` |
| `sh_dilatancy` | `str o None` | `None` |
| `families` | `list o None` | `None` |
| `hs_e50` | `float o None` | `None` |
| `hs_eoed` | `float o None` | `None` |
| `hs_eur` | `float o None` | `None` |
| `hs_m` | `float o None` | `None` |
| `hs_pref` | `float o None` | `None` |
| `hs_rf` | `float o None` | `None` |
| `hs_k0` | `float o None` | `None` |
| `hs_tension` | `float o None` | `None` |
| `hs_ocr` | `float o None` | `None` |
| `hs_smin` | `float o None` | `None` |
| `hs_internal` | `str o None` | `None` |
| `hs_ei` | `float o None` | `None` |
| `hs_alpha` | `float o None` | `None` |
| `hs_kskc` | `float o None` | `None` |

### `pile_add` (edita)

Put a pile along the polyline ``vertices`` (its head at the first;
spec 016, D7): its section (a liner property of beams, elastic, PER
PILE), the joint property of its shaft, its spacing S out of the plane
(m), its diameter (m) and perimeter (none: pi D), its tip (stiffness kPa/m,
area m2, none: pi D^2 / 4, resistance kN per pile, none: no tip), and
whether its head is open. The engine works per metre: the section, the
tip and the head force are divided by S, the shaft's forces scaled by
perimeter / (2 S).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `section` | `str` | obligatorio |
| `shaft` | `str` | obligatorio |
| `vertices` | `list` | obligatorio |
| `project_id` | `str o None` | `None` |
| `spacing` | `float` | `1.0` |
| `diameter` | `float` | `1.0` |
| `perimeter` | `float o None` | `None` |
| `tip_stiffness` | `float` | `0.0` |
| `tip_area` | `float o None` | `None` |
| `tip_resistance` | `float o None` | `None` |
| `open_head` | `bool` | `True` |
| `install` | `str o None` | `None` |
| `name` | `str` | `''` |

### `pile_delete` (edita)

Delete a pile, by its index, and its line.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `pile` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `pile_edit` (edita)

Change a pile, by its index: its properties, its numbers, the stage
it is installed in, and the force at its head per pile in stages
(``head_loads``: {stage id: [fx, fy]} in kN, totals; the stages not
named keep theirs).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `pile` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |
| `section` | `str o None` | `None` |
| `shaft` | `str o None` | `None` |
| `spacing` | `float o None` | `None` |
| `diameter` | `float o None` | `None` |
| `perimeter` | `float o None` | `None` |
| `tip_stiffness` | `float o None` | `None` |
| `tip_area` | `float o None` | `None` |
| `tip_resistance` | `float o None` | `None` |
| `open_head` | `bool o None` | `None` |
| `head_loads` | `dict o None` | `None` |
| `install` | `str o None` | `None` |
| `name` | `str o None` | `None` |

### `region_excavate` (edita)

Excavate (or fill) the region that holds (x, y) from ``stage`` on,
or in that stage only.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `x` | `float` | obligatorio |
| `y` | `float` | obligatorio |
| `stage` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `excavated` | `bool` | `True` |
| `this_stage_only` | `bool` | `False` |

### `region_release` (edita)

The fraction (0 to 1, a total) of the excavation force of the region
that holds (x, y) released by the end of ``stage``, from it on while
the region stays excavated, or in it only; the rest is held on its
boundary (spec 012, D1). 1, the default, releases it all.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `x` | `float` | obligatorio |
| `y` | `float` | obligatorio |
| `stage` | `str` | obligatorio |
| `released` | `float` | obligatorio |
| `project_id` | `str o None` | `None` |
| `this_stage_only` | `bool` | `False` |

### `stage_add` (edita)

Insert a stage at ``index`` (0 is in front; by default the end). It
copies the stage before it, or the first one in front of it.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `index` | `int o None` | `None` |
| `name` | `str` | `''` |
| `stage` | `str o None` | `None` |

### `stage_consolidation` (edita)

Whether a stage is a consolidation (spec 019, D5): it couples the pore
water of its porous materials (those with a hydraulic property) and of
the undrained ones, and lasts from the time of the stage before (0 for
the first) to its own, ``time`` (s; stage_time's), its loads linear in
time along it. A stage that is not is an instant: only its undrained
materials are coupled, with no time. The excess drains where the stage
has a condition of the flow of a head or of a seepage face
(flow_condition_set); elsewhere the boundary is impermeable. The steps of
the stage (analysis_configure) are its steps of time; theta, the
scheme's. ``initial_excess`` (kPa, 0 by default; spec 041, D6) is added to
the excess of every coupled element when the stage starts: what it leaves
out of balance goes in along the stage, as its loads do.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `stage` | `str` | obligatorio |
| `consolidation` | `bool` | obligatorio |
| `time` | `float o None` | `None` |
| `project_id` | `str o None` | `None` |
| `initial_excess` | `float o None` | `None` |

### `stage_delete` (edita)

Delete a stage, and its column of every table.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `stage` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `stage_rename` (edita)

Give a stage another name (its id stays).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `stage` | `str` | obligatorio |
| `name` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `stage_seismic` (edita)

The pseudo-static coefficients of a stage (spec 020, D5-D7), totals
like the loads: kh positive to the right (+x), kv positive up (+y); the
body force of every point of the ground is gamma (kh, kv - 1), not that
of the loads, the ponded water or the supports. ``onward``: the same in
every later stage too (a stage without them has none).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `stage` | `str` | obligatorio |
| `kh` | `float` | `0.0` |
| `kv` | `float` | `0.0` |
| `project_id` | `str o None` | `None` |
| `onward` | `bool` | `False` |

### `stage_summary`

What changes in each stage (spec 012, D8): the regions excavated and
those that enter, the changes of material, the fractions released, the
conditions that start and stop acting, and the factors that change.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |

### `stage_table` (edita)

Edit the table of the stages as one step to undo. ``edits``, done in
order: {"insert": index} puts in a stage as stage_add does, {"delete":
index} takes one out (indices from 0, in the table as the edits before
leave it). ``stages_values``: then, one entry per stage of the result,
with what changes of it: {"name", "time" (s, or null), "consolidation",
"dynamic", "initial_excess" (kPa)}. ``time_step``: the step of the dynamic stages (s). The model
is checked once, at the end.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `edits` | `list o None` | `None` |
| `stages_values` | `list o None` | `None` |
| `time_step` | `float o None` | `None` |
| `project_id` | `str o None` | `None` |

### `stage_time` (edita)

The time of a stage for a transient flow (spec 018, D2): seconds from
the start of the transient to the end of the stage (none: no time). The
times of a transient grow strictly; only the first stage may have 0, and
then it is the steady flow of its conditions.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `stage` | `str` | obligatorio |
| `time` | `float o None` | `None` |
| `project_id` | `str o None` | `None` |

### `tension_crack_set` (edita)

The water of a tension crack (a boundary of type tension_crack; spec
020, D3): dry, filled (to the ground), percent_filled (percent of the
crack's depth), filled_below_elevation (elevation), filled_to_depth
(depth below the ground), use_water_table or use_piezometric (up to the
water surface ``surface`` of that kind, which has to cover the zone: spec
041, D3); its pressure, gamma_w times the depth below the
level, acts as a pore pressure in the zone above the line, the larger
with any other.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `boundary` | `str` | obligatorio |
| `water` | `str` | `'dry'` |
| `percent` | `float` | `100.0` |
| `elevation` | `float o None` | `None` |
| `depth` | `float o None` | `None` |
| `surface` | `str o None` | `None` |
| `project_id` | `str o None` | `None` |

### `ubiquitous_set` (edita)

The post-process of ubiquitous joints (spec 025, D8, D21): up to
three families [{"inclination": degrees from x to the trace of the
planes, anticlockwise, "property": the id of a Mohr-Coulomb or
Barton-Bandis joint property}] ([] takes it away) and ``rock``, whether
the factor is the least of the joints and of the strength factor of the
rock (false: of the joints only). The factor is read from the results
(quantity ubiquitous_factor): it changes none, and the results stay
valid.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `families` | `list` | obligatorio |
| `project_id` | `str o None` | `None` |
| `rock` | `bool` | `False` |

## results

### `bolt_forces`

The forces of the bolts in a stage (spec 014, D13), PER BOLT (the
engine works per metre out of the plane and they are multiplied by the
spacing, D6), TENSION POSITIVE: per bar along each bolt from its head,
its distance (m) and N (kN), whether it is at its limit, marked (broken)
or a constant force (its pretension); per point of its interface, s,
tau (kN/m, positive when the bolt pulls the ground towards its tail: a
pull-out gives tau < 0 at the head), the slip (m) and whether it slips;
per point, the displacement along the bolt (m). ``bolt``: one only (its
index). Per bolt, the largest N and how many bars and points are at
their limit.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `bolt` | `int o None` | `None` |
| `allow_invalid` | `bool` | `False` |

### `consolidation_results`

The coupling to the pore water, stage by stage (spec 019; spec 041,
D7), of the stages that have it: how long it lasted (s; 0, an instant),
theta, how many elements were coupled, the largest excess at a node at its
end (kPa, its absolute value) and its degree of consolidation ``degree``,
U = 1 - (the integral of the excess over the coupled ground at its end) /
(that at the start of the stage ``since``, the first of the
consolidations in a row it belongs to). It is that of the dissipation,
not of the settlement; None for an instant, and where ``since`` starts
without excess. With excesses of both signs, or with loads that go in
along the way, it may leave 0 to 1.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `allow_invalid` | `bool` | `False` |

### `flow_lines`

The flow lines of a stage: through each point of ``points_xy``, or
``count`` of them started across the mean flow (one of the two). Each,
a list of points, straight in every triangle.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `points_xy` | `list o None` | `None` |
| `count` | `int o None` | `None` |
| `allow_invalid` | `bool` | `False` |

### `flow_results`

The flow of a stage of the results (spec 017): whether it converged,
its passes, the stage it was solved in (a stage with the data of the one
before takes its result), the range of the total head (m), the balance
(m3/s per metre: what enters by the nodes of given head and by the
fluxes applied, what leaves, and the imbalance), the nodes of the seepage
face held at P = 0, the flux across every discharge section of the model
(positive to the left of the way it is drawn) and its notes (the
conditions ignored, the suction cut, the total heads above the ground
where no water table ponds, the warnings of the solver; in a transient,
spec 018: the time of the stage, its time steps and dt, the water stored
at its end and its change in the stage, the suction taken by a chi).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `allow_invalid` | `bool` | `False` |

### `flow_section`

The flux across a polyline ([[x, y], ...]) in a stage, m3/s per
metre, positive to the left of the way it is drawn: exact with the
velocity constant in every triangle of the flow.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `vertices` | `list` | obligatorio |
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `allow_invalid` | `bool` | `False` |

### `joint_values`

The joints in a stage (spec 015, D8): per joint, its pairs of nodes
along it from its first vertex, each with its distance s (m), its place,
sigma_n (kPa, COMPRESSION POSITIVE), tau (kPa, positive when its plus
face, on its left, slides towards its end), the jumps d_n (m, positive
when it opens) and d_s, the plastic slip, its state (elastic, slipping,
open) and whether it is on its residual. ``joint``: one only (its
index). What is not in the stage is not there. Per joint, the largest
sigma_n and |tau| and how many pairs slip or are open.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `joint` | `int o None` | `None` |
| `allow_invalid` | `bool` | `False` |

### `liner_forces`

The forces of the liners in a stage (spec 013, D13), one row per beam
along each liner from its start: its ends and their distance along it
(m), N (kN/m, COMPRESSION POSITIVE), V (kN/m) and M (kN m/m) at each end,
M positive pulling the face on the right of the liner's direction and V
= dM/ds, and at a node between two beams N and V on the bisector of the
two (D17); whether a point of the beam yielded; and the N and M of every
component of its section at its points. ``liner``: one liner only (its
index). Per liner, the largest |N|, |V| and |M| and the beams that
yielded.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `liner` | `int o None` | `None` |
| `allow_invalid` | `bool` | `False` |

### `link_forces`

The axial links in a stage (spec 016, D6, D8): the geosynthetics (a
liner or the liner of an interface), the tips of the piles and the static
springs (N = k times the displacement along +x or +y since it was
installed, in their strain; the ground gets -N: spec 042, D14), by their
OWNER (the liners, the interfaces, the piles, then each kx and ky of the
springs in the order of the conditions), each link
along it: its ends, their distance along it (m), N (kN/m, TENSION
POSITIVE, per metre out of the plane; a pile's tip in compression is
negative, times the spacing per pile), the strain, its state (elastic,
slack, at_limit) and whether it is on its residual. ``owner``: one only.
Per owner, the largest and the smallest N, and how many are slack or at
their limit.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `owner` | `int o None` | `None` |
| `allow_invalid` | `bool` | `False` |

### `results_deformed`

The deformed mesh of a stage (spec 037, D12): every node at
x + scale u (``scale`` None: the automatic one, the largest displacement
drawn as 5 % of the mesh) and the elements active; with ``reference``
(D14), u is the displacement since that stage. Each copy of a node at a
joint moves with its own displacement. An element an XFEM joint cuts is
not in ``elements``: ``parts`` has the sides of each of its parts, on its
side of the joint, [[x0, y0], [x1, y1]] (spec 040, D38).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `scale` | `float o None` | `None` |
| `reference` | `str o None` | `None` |
| `allow_invalid` | `bool` | `False` |
| `trial` | `int o None` | `None` |
| `as_arrays` | `bool` | `False` |

### `results_field`

A quantity ready to be drawn: the triangles of every active element
subdivided (level), their values and the range of the legend
(auto_stage, auto_all or custom). With ``as_arrays`` the arrays as they
are (for the interface, in the same process); otherwise as lists.
``trial``: of a trial of the strength reduction instead of a stage.
A quantity of the flow (total_head, pressure_head, flow_pressure,
discharge_x, discharge_y, discharge, gradient, permeability_x,
permeability_y) is drawn on the triangles of the flow of the stage.
``statistic`` (spec 027): "base" (the calculation with the means, the
default), or of the probabilistic analysis "mean", "std" (the standard
deviation), "cv" (std / |mean|) or "yield" (the probability of yielding
of each element; the quantity is then not read), "condition" (mu + k
sigma, ``k`` from -3 to 3); with a statistic, ``range_mode``
"three_sigma" fixes the legend to mu - 3 sigma ... mu + 3 sigma.
``sample``: of a sample of the probabilistic analysis kept (its number,
from 1) instead of the results (spec 027, D33).
``deformed`` (spec 037, D12): on the deformed shape, every node at
x + scale u (``scale`` None: the automatic one, the largest displacement
drawn as 5 % of the mesh); the factor used is in ``scale``.
``reference`` (spec 037, D14): the id of a stage whose values are taken
from those of this one (the field of the difference); its legend's range
is of this stage or custom.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `quantity` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `level` | `int` | `2` |
| `absolute` | `bool` | `False` |
| `range_mode` | `str` | `'auto_stage'` |
| `low` | `float o None` | `None` |
| `high` | `float o None` | `None` |
| `allow_invalid` | `bool` | `False` |
| `as_arrays` | `bool` | `False` |
| `trial` | `int o None` | `None` |
| `statistic` | `str` | `'base'` |
| `sample` | `int o None` | `None` |
| `k` | `float` | `0.0` |
| `deformed` | `bool` | `False` |
| `scale` | `float o None` | `None` |
| `reference` | `str o None` | `None` |

### `results_open`

The state of the results beside the model's file (valid, stale,
incomplete, cancelled, missing, damaged), who wrote them, their stages
and what decided them (the values written with them, rule 12). Of each
stage, how it was solved: its increments (None in results of before
the v0.0.17, which did not keep them), how many converged at the
rounding floor and not within the tolerance, the most iterations one
took and the cuts. ``failed``: of a calculation stopped by a stage that
did not converge, the load factor that stage reached, the smallest
increment it tried, and how many increments converged and were cut
before it stopped. ``ssr``: the strength reduction (None without it):
its stage, status, factor, interval, why the search stopped, and its
table of trials, each with its index (``trial`` in the other results
operations), factor, whether it converged, how far it got and whether
it has fields. ``dynamic`` of a stage (None for a static one, spec 028):
the time of its end, the error of its steps, the smallest and the
largest step, its notes, how many steps and its history points.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |

### `results_query`

A quantity along a line or polyline (points_xy; n points along it, or
its vertices), on a boundary (at distance to a side), at every node, at
every integration point, at (x, y) in the stage (at), or at (x, y)
through the stages (history). ``trial``: of a trial of the strength
reduction instead of a stage (its index in results_open's ssr). A
quantity of the flow (spec 017) is asked at (x, y) only (``at``): its
value in the triangle of the flow that holds the point, or through the
stages (``history``; the heat too, spec 040, D35). line_sigma_n and
line_tau (D32), the normal and the shear stress on the line, are asked
along a line only. ``reference``
(spec 037, D14): the id of a stage whose values are taken from those of
this one. In a history, ``solved`` false is no failure: nothing changed
in that stage, as ``why`` says (not with the flow, the heat, a history or a trial).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `quantity` | `str` | obligatorio |
| `kind` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `points_xy` | `list o None` | `None` |
| `n` | `int o None` | `None` |
| `boundary` | `str o None` | `None` |
| `distance` | `float` | `0.0` |
| `side` | `str o None` | `None` |
| `x` | `float o None` | `None` |
| `y` | `float o None` | `None` |
| `allow_invalid` | `bool` | `False` |
| `trial` | `int o None` | `None` |
| `sample` | `int o None` | `None` |
| `reference` | `str o None` | `None` |

### `results_report`

The report of the model and of its results (text or html), and, with
``path``, written to that file; or its sections, each with its key,
title and rows (``sections``: the window says them in the reader's
language, each line carries its code).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `format` | `str` | `'text'` |
| `path` | `str o None` | `None` |
| `overwrite` | `bool` | `False` |

### `results_summary`

The extremes of each quantity at the points and at the nodes, where
they are; the greatest displacement; the reactions, in total and (with
valid results) by boundary. ``trial``: of a trial of the strength
reduction instead of a stage.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `quantities` | `list o None` | `None` |
| `allow_invalid` | `bool` | `False` |
| `trial` | `int o None` | `None` |
| `sample` | `int o None` | `None` |

### `results_table`

Write a query as a CSV table (spec 005, D15), in the units the model
shows; another existing file is not replaced unless ``overwrite``.
``trial``: of a trial of the strength reduction instead of a stage.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `path` | `str` | obligatorio |
| `quantity` | `str` | obligatorio |
| `kind` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `points_xy` | `list o None` | `None` |
| `n` | `int o None` | `None` |
| `boundary` | `str o None` | `None` |
| `distance` | `float` | `0.0` |
| `side` | `str o None` | `None` |
| `x` | `float o None` | `None` |
| `y` | `float o None` | `None` |
| `overwrite` | `bool` | `False` |
| `allow_invalid` | `bool` | `False` |
| `trial` | `int o None` | `None` |
| `sample` | `int o None` | `None` |

### `results_yielded`

The integration points that yielded in the last step of a stage
(spec 008, D11), with their mode: bits 1 shear, 2 tension, 4 residual;
and the points at their residual strength, yielding now or not. Counts
by mode. Results of before v0.0.20 have no mode: refused by name.
``trial``: of a trial of the strength reduction instead of a stage.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `allow_invalid` | `bool` | `False` |
| `trial` | `int o None` | `None` |
| `sample` | `int o None` | `None` |

### `support_evolution`

A quantity of a support followed stage by stage (spec 016, D12): at
the point of support ``owner`` of ``kind`` (liners, bolts, joints,
links) nearest to the distance ``s`` (m) along it; ``quantity``, a
column of its table (support_table). A stage where it has no value
gives none with its reason.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `kind` | `str` | obligatorio |
| `owner` | `int` | obligatorio |
| `s` | `float` | obligatorio |
| `quantity` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `allow_invalid` | `bool` | `False` |

### `support_table`

The table of the supports of a kind in a stage (spec 016, D12):
``kind`` liners, bolts, joints or links; the numbers the window draws,
and the rows of the elements with no value in the stage with the cells
empty and the reason (not installed, excavated). ``owner``: one only.
With ``path``, written as CSV (another existing file is not replaced
unless ``overwrite``).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `kind` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `owner` | `int o None` | `None` |
| `path` | `str o None` | `None` |
| `overwrite` | `bool` | `False` |
| `allow_invalid` | `bool` | `False` |

### `thermal_results`

The heat of a stage of the results (spec 029): the range of the
temperature (C), the balance (what entered by the imposed temperatures,
the convection, the fluxes and the sources, and what was stored; W per
metre in a steady state, J per metre in a transient), the heat across
every section of the model (positive to the left of the way it is
drawn), the temperature of every history point at every instant, and
the notes (steady or transient, theta, the capacity, the steps, the
initial field, the iteration of a table, the warnings, the conditions
left out, the adiabatic boundary).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `allow_invalid` | `bool` | `False` |

### `thermal_section`

The heat across a polyline ([[x, y], ...]) in a stage, W per metre
(the whole ring in axisymmetry), positive to the left of the way it is
drawn.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `vertices` | `list` | obligatorio |
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `allow_invalid` | `bool` | `False` |

### `volume_loss`

The volume loss of an excavation (spec 040, D33), in plane strain: of
the closed ``boundary`` in a stage (or since the stage ``reference``),
``settlement``, V_s (m2), the net settlement of the ground surface along
x; ``trough``, its part where the surface goes down; ``lost``, the area
the excavation loses (the displacement along the normal out of the
ground, integrated along it); ``area``, A_0, that it encloses
undeformed; and ``ratio``, V_L = V_s / A_0. In a ground that does not
change its volume, with base and sides that do not move along their
normal, V_s and the area lost are the same. ``surface``: [x, settlement]
of every node of the surface.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `boundary` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `reference` | `str o None` | `None` |
| `allow_invalid` | `bool` | `False` |

## statistics

### `random_variable_delete` (edita)

Take a random variable away (a correlation with it goes too).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `target` | `str` | obligatorio |
| `parameter` | `str` | obligatorio |
| `target_id` | `str` | `''` |
| `project_id` | `str o None` | `None` |

### `random_variable_list`

The random variables of the model, with their means (the model's
values), and every parameter the model offers for one, with its value
(of a material some region has, of a joint property something uses, of
the field stress).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |

### `random_variable_set` (edita)

Add a random variable, or change the one of that object and
parameter: target "material", "joint" (a joint property) or "field";
target_id the material's or the joint property's id, or for the field
"" (the constant one) or the number of a stratum from 1 (the
gravitational one); parameter one of those random_variable_list offers.
Its mean is the model's value. distribution (normal, uniform,
triangular, beta, exponential, lognormal, gamma), std_dev, rel_min and
rel_max (how far below and above the mean it may go: Monte Carlo and the
Latin hypercube need them, and the sensitivity sweeps them),
correlated_with (another parameter of the same object) and correlation
(-1 to 1; Monte Carlo and the Latin hypercube); uncorrelated true takes
the correlation away.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `target` | `str` | obligatorio |
| `parameter` | `str` | obligatorio |
| `target_id` | `str` | `''` |
| `project_id` | `str o None` | `None` |
| `distribution` | `str o None` | `None` |
| `std_dev` | `float o None` | `None` |
| `rel_min` | `float o None` | `None` |
| `rel_max` | `float o None` | `None` |
| `correlated_with` | `str o None` | `None` |
| `correlation` | `float o None` | `None` |
| `uncorrelated` | `bool` | `False` |

### `statistics_configure` (edita)

Change the probabilistic analysis: active (true or false: done after
the stages when computing), method ("point_estimate": Rosenblueth's
two-point estimates, 2^n calculations; "monte_carlo"; "latin_hypercube",
the default; "sensitivity": every variable alone from its minimum to its
maximum), samples (of Monte Carlo and the Latin hypercube, 100 by
default), seed (1 by default), points (of the sensitivity, 11 by
default) and keep_samples (keep every sample's results, in
<model>.samples, false by default). Without arguments it changes nothing
and returns the settings, with how many calculations they make (the
base not counted), whether that is above the threshold of the warning,
and what keeping the samples would take (the size of the results with
the means times the calculations, when there are results).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `active` | `bool o None` | `None` |
| `method` | `str o None` | `None` |
| `samples` | `int o None` | `None` |
| `seed` | `int o None` | `None` |
| `points` | `int o None` | `None` |
| `keep_samples` | `bool o None` | `None` |

### `statistics_get`

What the probabilistic analysis of the results gives: its method and
what it was computed with, the variables with their means, the samples
by state (those that failed, with why), and, with a strength reduction,
the factor of every sample, their mean and standard deviation, the
probability of a factor below ``threshold`` (1 by default) by the normal
of that mean and deviation and, with Monte Carlo and the Latin
hypercube, as the fraction of the samples (each with its method), the
reliability index and the histogram; with the sensitivity, the curves
of every variable and where the factor crosses the threshold.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `threshold` | `float` | `1.0` |
| `allow_invalid` | `bool` | `False` |

### `statistics_query`

A statistic of the probabilistic analysis ("mean", "std", "cv",
"yield" or "condition", mu + k sigma) of a quantity in a stage: at (x,
y) (kind "at", interpolated from the nodes of its element as it is drawn,
one row per material at a contact) or at every integration point (kind
"points", the engine's values; not of a displacement). Kinds "line"
(points_xy, n points along it or its vertices) and "boundary" (its
vertices or n per segment, at distance to a side): the curve of error,
the mean and the standard deviation at every point (spec 027, D31; the
statistic is not read).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `quantity` | `str` | obligatorio |
| `statistic` | `str` | `'mean'` |
| `kind` | `str` | `'at'` |
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `x` | `float o None` | `None` |
| `y` | `float o None` | `None` |
| `allow_invalid` | `bool` | `False` |
| `k` | `float` | `0.0` |
| `points_xy` | `list o None` | `None` |
| `n` | `int o None` | `None` |
| `boundary` | `str o None` | `None` |
| `distance` | `float` | `0.0` |
| `side` | `str o None` | `None` |

### `statistics_supports`

The statistics of the supports in a stage (spec 027, D29): of every
beam of a liner, the mean and the standard deviation of N, V and M at
its two ends (N compression positive) and the probability that it
yields; of every bar of a bolt, those of N (tension positive, per bolt)
and the probability that it is at its limit; of every bolt, those of
its N of the largest magnitude and of the share of its length at the
limit (%); of every point of a joint (spec 040, D36), those of sigma_n
(compression positive), tau, d_n and d_s, and the share of the samples
in which it slips and in which it is open.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `allow_invalid` | `bool` | `False` |

### `statistics_table`

Write a CSV table of the probabilistic analysis (spec 027, D32), in
UTF-8 with a point as the decimal mark, its header saying what it is
(the method, the seed, the variables with their means, the model's
fingerprint): what "samples" (a row per sample: the values of the
variables, its state, its factor and why, and per stage the largest
displacement and the fraction yielded) or "line" / "boundary" (the curve
of error of ``quantity``: the mean, the standard deviation and the
coefficient of variation at every point, as statistics_query), or
"liners", "bolts" or "joints" (the statistics of the supports of a stage,
as statistics_supports; spec 040, D36). Another
existing file is not replaced unless ``overwrite``.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `path` | `str` | obligatorio |
| `what` | `str` | `'samples'` |
| `project_id` | `str o None` | `None` |
| `quantity` | `str o None` | `None` |
| `stage` | `str o None` | `None` |
| `points_xy` | `list o None` | `None` |
| `n` | `int o None` | `None` |
| `boundary` | `str o None` | `None` |
| `distance` | `float` | `0.0` |
| `side` | `str o None` | `None` |
| `overwrite` | `bool` | `False` |
| `allow_invalid` | `bool` | `False` |

## thermal

### `climate_delete` (edita)

Delete a climate (one no surface balance uses).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `climate` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `climate_set` (edita)

A climate of the surface energy balance (spec 035, D15-D19), new or
changed: ``values``, an object with any of air (C), wind (m/s), albedo,
each with its ``*_function`` (the id of a function of time); emissivity_soil,
emissivity_air, air_capacity (Ca, J/m3/C) and reference_height (m), with no
default; displacement, roughness_heat, roughness_momentum (m; 0, 0.001,
0.001: bare soil); stability ("richardson" or "neutral"); solar_method
("measured": solar, W/m2, and solar_function; "calculated": latitude,
degrees, day, the day of the year at t = 0, and sunshine, n/N, with
sunshine_function, a_s 0.25 and b_s 0.50: the FAO-56); evaporation (m/s of
water, 0) and evaporation_function; null clears a value. A new climate
needs every value without a default at once.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `climate` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `values` | `dict o None` | `None` |

### `heat_section_delete` (edita)

Delete a section of heat transfer, by its index.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `section` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `heat_section_set` (edita)

A section of heat transfer: a polyline [[x, y], ...] across which the
heat of the results is integrated (positive to its left).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `vertices` | `list` | obligatorio |
| `project_id` | `str o None` | `None` |
| `name` | `str` | `''` |

### `temperature_grid_delete` (edita)

Delete a grid of temperatures (one no material uses).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `grid` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `temperature_grid_set` (edita)

A grid of temperatures (spec 035, D7), new or changed: its points
[[x, y, T], ...] (m, C) and its method, one of the core's
ScatteredField: "inverse_distance", "tin", "thin_plate_spline" or
"linear_by_elevation" (no default). A material takes it with
``thermal_property_set(grid=...)``.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `grid` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `points_xyt` | `list o None` | `None` |
| `method` | `str o None` | `None` |
| `name` | `str o None` | `None` |

### `thermal_condition_delete` (edita)

Delete a thermal condition, by its index.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `condition` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `thermal_condition_set` (edita)

A thermal condition on a stretch of a boundary or at a vertex:
"temperature" (C), "flux" (along a stretch, W/m2, positive into the
ground), "nodal_flux" (at a vertex, W per metre, positive into the
ground; the whole ring in axisymmetry) or "convection" (along a
stretch: value, the temperature of the medium, C, and h, W/m2/C). Its
value in every stage (``value``; ``values``: {stage id: value} for some),
times the function of time ``function`` (one of the model's, D8) when
given. ``active_stages``: the ids of the stages where it acts (every
one). A vertex rules over a stretch at its node. A boundary without
condition is adiabatic. With ``condition`` (its index), that one is
changed instead.

Spec 035: a temperature may take the n-factors of TM 5-852-6
(``n_freezing``, ``n_thawing``; 1, none): its value is the air's, T_a,
and the ground takes n_thawing T_a above 0 C and n_freezing T_a below. A
convection may take ``h_function``, a function of time that multiplies
h. "thermosyphon" (along a stretch): a convection to the air (value, C)
through h (times h_function) that works only while the air is at
``maximum`` C or colder and the ground is warmer than the air by
``difference`` C or more (both needed; a transient only).
"surface_balance" (along a stretch): the surface energy balance of the
climate ``climate`` (climate_set); its values are 0.

Spec 041 (D9): a temperature on a stretch may have another value at its
end (``end_value`` in every stage; ``end_values``: {stage id: value} for
some, the others as they are, or as the start): between the value, at its
start, and that one it is linear along the stretch. An empty
``end_values`` takes it away: one value all along.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `kind` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `value` | `float o None` | `None` |
| `values` | `dict o None` | `None` |
| `boundary` | `str o None` | `None` |
| `start` | `list o None` | `None` |
| `end` | `list o None` | `None` |
| `vertex` | `list o None` | `None` |
| `h` | `float o None` | `None` |
| `function` | `str o None` | `None` |
| `active_stages` | `list o None` | `None` |
| `name` | `str` | `''` |
| `condition` | `int o None` | `None` |
| `n_freezing` | `float o None` | `None` |
| `n_thawing` | `float o None` | `None` |
| `h_function` | `str o None` | `None` |
| `maximum` | `float o None` | `None` |
| `difference` | `float o None` | `None` |
| `climate` | `str o None` | `None` |
| `end_value` | `float o None` | `None` |
| `end_values` | `dict o None` | `None` |

### `thermal_property_set` (edita)

The thermal property of a material: conductivity k1 (W/m/C, no
default), ratio k2/k1 (1) and the angle of k1 from x (degrees,
anticlockwise, 0), or a table [[T, k1], ...] of the conductivity with
the temperature (straight between its points, constant beyond them; an
empty list removes it); capacity, the volumetric heat capacity rho c
(J/m3/C; a transient needs it), source (W/m3, 0) and initial, its own
initial temperature (C); expansion, the linear thermal expansion alpha
(1/C, 0: none; spec 030): with it the temperature of every stage after the
first strains the material in the stress analysis. ``freezing`` (spec 033),
the water of the material that freezes, an object with any of: porosity and
content (the volumetric water content, water and ice; both needed),
dry_density (kg/m3), curve ("linear" with solidus, "exponential" with width,
or "table" with table [[T, f], ...]), liquidus (C, 0), residual (0), latent
(true), capacity ("constant": the property's; "components" with solid_heat,
J/kg/C), law ("": the property's conductivity; "johansen" with
solid_conductivity, texture "coarse"/"fine" and dry "natural"/"crushed";
"cote_konrad" with solid_conductivity, kappa_unfrozen, kappa_frozen, chi and
eta; quartz, the quartz content 0 to 1, in place of solid_conductivity);
curve "anderson_tice" with surface, the specific surface (m2/g), liquidus 0
and no residual; curve "retention" (spec 041, D10; Dall'Amico et al. 2011),
the unfrozen water of the retention of the hydraulic property of the
material, liquidus 0 and no residual; content_source ("given"; "flow": the
water content of each element is that of the flow of the stage, by the same
retention, and content is not given); the values given change those it has; an empty object
removes it. ``grid`` (spec 035, D7): the id of a temperature grid that
gives the material its temperature (the start of a transient, or the
static one) in place of ``initial``; an empty string removes it.
``clear`` removes the property.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `material` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `conductivity` | `float o None` | `None` |
| `ratio` | `float o None` | `None` |
| `angle` | `float o None` | `None` |
| `table` | `list o None` | `None` |
| `capacity` | `float o None` | `None` |
| `source` | `float o None` | `None` |
| `initial` | `float o None` | `None` |
| `expansion` | `float o None` | `None` |
| `freezing` | `dict o None` | `None` |
| `grid` | `str o None` | `None` |
| `clear` | `bool` | `False` |

### `thermal_run`

Solve the heat of every stage alone, without the analysis of the
stresses and without writing its results, and say what it gave: per
stage what thermal_results says. The fields are drawn from the results
of the calculation (analysis_run), which solves the heat too.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |

### `thermal_settings` (edita)

Change the thermal analysis: enabled (the heat of every stage is
solved with the calculation), transient (each stage evolves over its
time from the one before; false, each stage is its own steady state),
initial ("uniform": initial_temperature, C, no default, or that of each
material that gives its own; "steady": the steady state of the first
stage), theta (1, implicit; 1/2 to 1), lumped (the capacity at the
nodes; false, the consistent one), steps of every stage (10) and the
growth of each over the one before (1, equal), and the tolerance (C,
1e-4) and the passes (50) of the iteration of a conductivity given by a
table. The constants of the water and of the ice of the water that freezes
(spec 033, D13): water_density (kg/m3, 1000), latent_heat (J/kg, 333700),
water_heat and ice_heat (J/kg/C, 4187 and 2108), water_conductivity and
ice_conductivity (W/m/C, 0.6 and 2.24). advection (spec 034, D7; false):
the heat the water carries, with the Darcy velocity of the flow of every
stage, rho_w c_w from water_density and water_heat; every stage of the
heat needs its flow. static (spec 035, D10; false): no heat is solved;
every stage takes the temperature given by its materials (their grid,
their own, the model's), for the results and the thermal strain; not
transient, without advection nor active conditions. Without arguments it
changes nothing and returns the settings.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `enabled` | `bool o None` | `None` |
| `transient` | `bool o None` | `None` |
| `initial` | `str o None` | `None` |
| `initial_temperature` | `float o None` | `None` |
| `theta` | `float o None` | `None` |
| `lumped` | `bool o None` | `None` |
| `steps` | `int o None` | `None` |
| `growth` | `float o None` | `None` |
| `tolerance` | `float o None` | `None` |
| `max_iterations` | `int o None` | `None` |
| `water_density` | `float o None` | `None` |
| `latent_heat` | `float o None` | `None` |
| `water_heat` | `float o None` | `None` |
| `ice_heat` | `float o None` | `None` |
| `water_conductivity` | `float o None` | `None` |
| `ice_conductivity` | `float o None` | `None` |
| `advection` | `bool o None` | `None` |
| `static` | `bool o None` | `None` |

## water

### `discharge_section_delete` (edita)

Delete a discharge section, by its index.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `section` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `discharge_section_set` (edita)

Add a discharge section ([[x, y], ...], a polyline out of the mesh
across which the flow is integrated, positive to the left of the way it
is drawn) or change one (``section``, its index).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `vertices` | `list o None` | `None` |
| `name` | `str o None` | `None` |
| `section` | `int o None` | `None` |

### `drainage_set` (edita)

The coupling of a material to its pore water (spec 019): drainage
"drained" (the default) or "undrained" (in a stage that is an instant its
excess builds up with its volumetric strain, its strength and stiffness
the effective ones); porosity n and fluid_bulk, the bulk modulus of the
water Kw (kPa): 1/M = n/Kw; with no Kw the water is incompressible (the
default; the grains always are). Its permeability in a consolidation is
that of its hydraulic property (hydraulic_property_set). ``clear``:
["porosity", "fluid_bulk"] takes them back to none.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `material` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `drainage` | `str o None` | `None` |
| `porosity` | `float o None` | `None` |
| `fluid_bulk` | `float o None` | `None` |
| `clear` | `list o None` | `None` |

### `flow_condition_delete` (edita)

Delete a condition of the flow, by its index.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `condition` | `int` | obligatorio |
| `project_id` | `str o None` | `None` |

### `flow_condition_set` (edita)

A condition of the flow on a stretch of a boundary or at a vertex,
acting in every stage with the same value: "total_head" (m),
"pressure_head" (m), "zero_pressure", "nodal_flow" (at a vertex, m3/s per
metre, positive into the ground), "infiltration" (on a stretch, m/s,
positive into the ground) or "unknown" (a seepage face: P = 0 or Q = 0).
``seepage_face`` on a flux: the head of its nodes may not rise above
their elevation (unmarked by default). A boundary without a condition is
impermeable. With ``condition`` (its index), that one is changed
instead, keeping the stages it acts in.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `kind` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `boundary` | `str o None` | `None` |
| `start` | `list o None` | `None` |
| `end` | `list o None` | `None` |
| `vertex` | `list o None` | `None` |
| `value` | `float o None` | `None` |
| `seepage_face` | `bool` | `False` |
| `name` | `str` | `''` |
| `condition` | `int o None` | `None` |

### `flow_condition_stage` (edita)

A condition of the flow acting or not, and its value, from ``stage``
on (or in it only).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `condition` | `int` | obligatorio |
| `stage` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `active` | `bool o None` | `None` |
| `value` | `float o None` | `None` |
| `this_stage_only` | `bool` | `False` |

### `flow_run`

Solve the flow of every stage of the model alone, without the
analysis of the stresses and without writing its results, and say what
it gave (spec 017, D13): per stage what flow_results says. The fields
of the flow are drawn from the results of the calculation
(analysis_run), which always solves it first.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |

### `flow_settings` (edita)

The settings of the flow: the tolerance on the change of the heads
(m, 1e-4), the passes of the Picard loop (200), its relaxation (0.05 to
1, 0.5) and how many times a node of a seepage face may switch
(``core_switches``: the core's, max(25, ceil(10/w)), the default). The
transient flow (spec 018): ``transient`` (false: each stage is a
steady flow; true: each stage evolves over its time, stage_time's, from
the head at the end of the stage before), ``initial``, the field it
starts from ("steady", the steady flow of the conditions of the first
stage, the default; "pressure_head", a uniform
``initial_pressure_head`` in m; or "water_table", the head of the water
table ``initial_surface``, which must cover the flow), ``time_steps`` of a stage (0: the
core's automatic number) and ``step_iterations``, the Picard passes of
a time step (30). Every material of a transient needs its mv, and its
retention unless it stays saturated (hydraulic_property_set). Without arguments it changes nothing
and returns them.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `tolerance` | `float o None` | `None` |
| `max_iterations` | `int o None` | `None` |
| `relaxation` | `float o None` | `None` |
| `max_switches` | `int o None` | `None` |
| `core_switches` | `bool` | `False` |
| `transient` | `bool o None` | `None` |
| `initial` | `str o None` | `None` |
| `initial_pressure_head` | `float o None` | `None` |
| `time_steps` | `int o None` | `None` |
| `step_iterations` | `int o None` | `None` |
| `initial_surface` | `str o None` | `None` |

### `hydraulic_property_set` (edita)

The hydraulic property of a material for the flow: Ks (m/s, no
default), K2/K1 (1) and the angle of K1 from x (degrees, anticlockwise,
0), the permeability function k(psi) ``model`` ("constant", the default:
above the free surface the soil conducts with Ks; "brooks_corey" with
bc_lambda and bc_psi_b in kPa; "fredlund_xing" with fx_a in kPa, fx_b and
fx_c; "gardner" with gardner_a and gardner_n, suction in m; "van_genuchten"
with vg_alpha in 1/m, vg_n and vg_m, none for 1 - 1/n; "user" with
user_curve [[suction kPa, k m/s], ...], its first point is Ks) and its
floor kr_min (1e-6). Another function clears the parameters it does not
read. The retention of van Genuchten (1980; spec 018), for a transient
flow or a chi: wc_sat (theta_s), wc_res (theta_r), and wc_alpha (1/m)
and wc_n of its own when the function is not "van_genuchten" (with it,
vg_alpha, vg_n and vg_m are the retention's); mv (1/kPa), the
coefficient of volume compressibility of a transient (Ss = gamma_w mv),
or ``mv_source`` "elasticity", which takes it from the material: 1/E_oed
+ n/K_w (spec 041, D5; refused when its stiffness changes with the stress
or the depth; "given" by default). None of them has a default; without the
retention a material of a transient must stay saturated. ``clear``: the material has no hydraulic
property any more.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `material` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `ks` | `float o None` | `None` |
| `k2_k1` | `float o None` | `None` |
| `angle` | `float o None` | `None` |
| `model` | `str o None` | `None` |
| `kr_min` | `float o None` | `None` |
| `bc_lambda` | `float o None` | `None` |
| `bc_psi_b` | `float o None` | `None` |
| `fx_a` | `float o None` | `None` |
| `fx_b` | `float o None` | `None` |
| `fx_c` | `float o None` | `None` |
| `gardner_a` | `float o None` | `None` |
| `gardner_n` | `float o None` | `None` |
| `vg_alpha` | `float o None` | `None` |
| `vg_n` | `float o None` | `None` |
| `vg_m` | `float o None` | `None` |
| `user_curve` | `list o None` | `None` |
| `wc_sat` | `float o None` | `None` |
| `wc_res` | `float o None` | `None` |
| `wc_alpha` | `float o None` | `None` |
| `wc_n` | `float o None` | `None` |
| `mv` | `float o None` | `None` |
| `clear` | `bool` | `False` |
| `mv_source` | `str o None` | `None` |

### `hydraulic_set` (edita)

Change the water of a material: method "none", "water_table",
"piezometric" (u = gamma_w Hu h, h the vertical distance up to its water
surface, 0 above it), "ru" (u = ru times the vertical stress of the soil
column over the point and the ponded water), "constant" (u =
constant_u, kPa) or "fem" (u from the finite-element flow of the stage,
its suction cut unless a chi: its hydraulic property is hydraulic_property_set's, its
conditions flow_condition_set's); ``surface``: its water surface in every stage (the
surface of one stage is hydraulic_stage's); hu (0 to 1; none = the
model's default) or auto_hu (cos^2 of the slope of the surface, for
seepage parallel to it); use_grid (false: the grid of pressures does not
govern it). Another method puts back to their defaults the values it
does not read. ``clear``: ["hu"] sets Hu back to the default.
``surfaces``: the water surface of each stage, in the order of the
stages (an id, or none for no water in it), instead of ``surface``. With
"fem", ``chi`` is the effective stress over the free surface (spec 018):
"none" (the suction is cut, the default), "bishop" (chi = Sr), "bolzon"
(Se), "gudehus" (Sr (2 - Sr)) or "khalili" ((s/se)^-0.55, with
``chi_se`` in kPa); a chi needs the retention of the material
(hydraulic_property_set). ``clear``: ["chi_se"] takes se back to none.
The saturated unit weight is material_set's.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `material` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `method` | `str o None` | `None` |
| `surface` | `str o None` | `None` |
| `hu` | `float o None` | `None` |
| `auto_hu` | `bool o None` | `None` |
| `ru` | `float o None` | `None` |
| `constant_u` | `float o None` | `None` |
| `use_grid` | `bool o None` | `None` |
| `clear` | `list o None` | `None` |
| `surfaces` | `list o None` | `None` |
| `chi` | `str o None` | `None` |
| `chi_se` | `float o None` | `None` |

### `hydraulic_stage` (edita)

The water surface of a material from a stage on (or in that stage
only): its id, or none for no water in it. The material's method must
be water_table or piezometric.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `material` | `str` | obligatorio |
| `stage` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |
| `surface` | `str o None` | `None` |
| `this_stage_only` | `bool` | `False` |

### `water_grid_delete` (edita)

Delete the grid of pressures of the model.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |

### `water_grid_set` (edita)

Set the grid of pressures of the model, or change it: its points
([[x, y, value], ...]), what the values are (kind "total_head",
"pressure_head" or "pore_pressure", kPa) and the interpolation ("tps",
the thin plate spline, which reproduces a plane exactly; or "idw",
inverse distance). The grid governs every material that does not switch
it off (hydraulic_set use_grid) but those of Ru and of a constant u; a
water table cuts it to 0 above itself. Suction is cut to 0.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `points_xyv` | `list o None` | `None` |
| `kind` | `str o None` | `None` |
| `interpolation` | `str o None` | `None` |

### `water_settings` (edita)

Change the water settings of the model: gamma_w (the unit weight of
the water, kN/m3; 9.81 by default), default_hu (the Hu of a material
that gives none, 0 to 1) and auto_hu (the automatic Hu for every
material). Without arguments it changes nothing and returns them, with
the grid.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `gamma_w` | `float o None` | `None` |
| `default_hu` | `float o None` | `None` |
| `auto_hu` | `bool o None` | `None` |

### `water_surface_delete` (edita)

Delete a water surface; refused while a material uses it.

| Argumento | Tipo | Por defecto |
|---|---|---|
| `surface` | `str` | obligatorio |
| `project_id` | `str o None` | `None` |

### `water_surface_set` (edita)

Add a water surface (without ``surface``) or change one: kind
"water_table" (a free water surface: it ponds where it stands over the
ground, and below it a material that asks for it weighs saturated) or
"piezometric" (a pressure head measured in the ground: it neither ponds
nor makes anything saturated), its vertices ([[x, y], ...], an open
polyline with x growing or falling from one to the next: one level over
each x) and its name. A water surface is out of the mesh; a material
takes it with hydraulic_set, or here: ``materials``, the ids of the
materials that take it, in every stage, with the method of its kind
(the same step to undo).

| Argumento | Tipo | Por defecto |
|---|---|---|
| `project_id` | `str o None` | `None` |
| `surface` | `str o None` | `None` |
| `kind` | `str o None` | `None` |
| `vertices` | `list o None` | `None` |
| `name` | `str o None` | `None` |
| `materials` | `list o None` | `None` |
