# Compact ARC • simulated heat and airflow

**Screening only. No measurements or safety approval.** All results, graphics and solver logs here are **simulated**. All numerical inputs including geometry approximations, material values, loads, limits and solver settings are **assumed**, unless marked mfr. [Simulated results and images](RESULTS.md) · [CSV](results.csv) · [Iteration logs](logs/)

## What matters for recording • simulated

**Do not clear this design for hot-weather recording on these numbers.** At the assumed middle load (12.1 W) in still sun the simulated peak package reaches 102.2 °C, the SSD 94.4 °C and the hottest pack face 70.2 °C on the comparison mesh. Exact values are uncertain. A real device could throttle or shut down before that steady state.

The simulated lid sheds 12.30 W, tub 11.51 W and windows 0.21 W. That includes 11.92 W of absorbed sun as well as the assumed 12.1 W electronics and pack heat. Without sun the simulated paths carry 6.02, 5.93 and 0.15 W respectively. The plastic shell matters almost as much as the lid. These are **net surface paths**, not a way to trace individual chip watts.

**The SSD is the first performance concern.** Even without sun at low load its simulated 70.2 °C is right on the assumed 70 °C limit, well within modelling uncertainty. The battery is the safety concern. Keep charging locked out and instrument the pack face beside the drive. The gap, drive contact area and assumed block conductivity deserve particular scrutiny.

Three useful comparisons at the assumed middle load, ranked by simulated chip reduction against still sun:

1. Remove direct sun without blocking circulation. Simulated complete shade saves **13.7 °C chip / 6.8 °C pack**. The close white cover saves only **1.1 / 0.6 °C**. A screen can also obstruct cooling.
2. Maintain air movement over the outside. Simulated side wind saves **10.6 / 7.9 °C**, front wind **10.5 / 7.8 °C**. Wind is an environmental benefit, never a guaranteed design margin. The directional difference is too small to rely on.
3. Try the taller lid fins. Simulated 15 mm fins save **3.9 / 1.5 °C**. The simulated 10 mm option saves 2.55 / 0.88 °C. Check clearance before machining.

The simulated insulation variant lowers the pack face by **2.9 °C** while raising the chip by **0.5 °C** and the drive by **1.0 °C**. Do not add these independent gains. None of the middle-load cases clears every assumed discharge threshold. Next, measure real sustained rail power and log the controller, package, lid and pack through recording and cooldown with independent thermal protection. Validate the enclosure with a body-fitted flow model before using these differences to order tooling.

## Reproduce

From this checkout with Python 3.12 and a Linux shell, use a fresh environment and run:

```sh
python -m pip install -r requirements.txt
./run.sh
```

The runner reads [compact CAD parameters](../parameters.json), generates grids, solves the three powers consecutively for each scenario, writes logs and temporary compressed plot fields, then renders and validates all tables. A single example is `python solve.py sun 0`. Tags end in grid number, underscore and zero-based power index. Historical failed development logs are retained separately. The CAD is unchanged.

**Tool limitation.** No installed OpenFOAM. Extracting the package failed here with `tar: ./usr: Cannot mkdir: No space left on device`. The alternative is a small open-source finite-volume solver in this directory built on [SciPy](https://scipy.org/) and [NumPy](https://numpy.org/). It solves coupled solid and air energy with pressure-projected Darcy–Boussinesq flow. It does **not** solve full Navier–Stokes, resolve turbulence, wake separation or boundary layers, or use snappyHexMesh, fvDOM or OpenFOAM property tables. Wind gains and arrows in particular are qualitative. Numerical convergence cannot establish the accuracy of this approximation.

## Assumed inputs

| Heat source, W | Low | Middle | High |
|---|---:|---:|---:|
| RK3588 | 5 | 7 | 9 |
| NVMe writing | 1 | 1.5 | 2 |
| Both cameras together | 0.6 | 0.6 | 0.6 |
| Wireless | 0.5 | 1 | 2 |
| PCB losses | 1 | 1.5 | 2 |
| Battery | 0.3 | 0.5 | 1 |
| Total assumed | 8.4 | 12.1 | 16.6 |

- Each component heats its volume uniformly. Steady state, fixed dissipation even past throttling. Temperatures are package or block estimates. There is no junction model, duty cycle, transient duration or BMS cutoff.
- Conductivity in W/(m K) assumed PA12 and white shade 0.2, aluminium 167, gap pad and pack 3, glass 1, PCB 20 in plane and 0.5 normal, RK package 5, SSD, wireless and camera blocks 4, insulation 0.04. Perfect interfaces except for explicit layers.
- Air assumed constant near 40 °C at 1.125 kg/m³, 1007 J/(kg K), 0.0274 W/(m K), kinematic viscosity 1.72e−5 m²/s. Ambient and radiant surroundings 40 °C. Gravity 9.81 m/s² down. Still runs have buoyancy only. Front and side use 2 m/s along +Y and +X respectively.
- Solar assumed 1000 W/m² from +Z, except zero for full shade. First solid per column absorbs 0.35 on metal or 0.25 on white plastic. Vertical black band assumed 0.9 has zero projected area here. No oblique or diffuse solar load. Emissivity 0.85 on anodised lid including its underside and fins, 0.9 on other surfaces including internal parts. This treats the inner lid as anodised too.
- Limits assumed from the brief. **TODO** confirm actual silicon thermal policy, drive model and Ansmann 2447-3035-60 cell/BMS limits. [Parts register](../PARTS.md) has no specific NVMe SKU or verified pack datasheet. The 45 °C comparison is a warning against charging a hot pack. No charging during recording.

## Assumed geometry in mm

[mesh.py](mesh.py) defines all edges and solids. An aligned block approximation of revision 38483fa replaces the curved CAD, rotated cameras, seals, bracket details and fasteners. The dimensions below describe the solver, **not fabrication geometry**. The square tub truncates the nose. Do not rely on the relative wind ranking or local window flow.

- External domain 1300 × 1300 × 680, each dimension more than five times the corresponding CAD extent. Tub 192 × 192 × 79.4 with 2.8 side walls and floor. Lid 166 × 163 extending to Z 84.4, pedestal and pad 23 × 23, pad thickness 1. Sealed cavity, no mass transfer to outside. The rectangular top approximates the [CAD projection](../THERMAL.md).
- PCB 110 × 81.5 × 1.6 aligned to cells at Z 58.9, RK 33 × 32 × 3.4. Underboard wireless and SSD touch the board across their footprints. This idealised contact may exaggerate SSD heating. Pack 71 × 74.75 × 37.5 below the spreader with 3 air clearance. Insulation replaces this gap with 5 of foam over the overlap and drops the pack 2. **This confounds insulation and position. Verify floor clearance before considering it.**
- Two flat front camera boards on a conducting bracket connected to the floor, glass patches across an air space. No cable or tripod heat path. Optional full-width 2 thick white screen suspended 9 above metal with no conductive supports. Fin options use nine 2 × 117 blades, 8 clear spacing, 10 or 15 tall. Fins introduce extra grid lines. Shade images show the uppermost visible surface.
- Plot cells are shown unsmoothed. Vertical sections sample the RK centre line through the battery. External side wind uses XZ, others YZ. Arrows are normalised in-plane directions, colour encodes in-plane speed with a separate scale per panel. Grey in velocity maps is masked. The top view shows topmost solid cell temperatures. Pack face uses adjacent half-cell thermal resistances, averages use volume weighting. Shell peak is the maximum across the tub and glass solid cells, including inner walls, a conservative proxy for exterior skin.

## Method and checks

Finite volumes share a single flux per face. Series half-cell conduction handles discontinuous conductivity. Air advects sensible heat by first-order upwind flux. Atmospheric boundaries use ambient inflow, advective outflow and a conductive connection to ambient. Buoyant acceleration uses temperature rise divided by ambient absolute temperature. Pressure projection enforces continuity in each air region with an internal pressure reference and zero external boundary gauge pressure. Mobility uses assumed relaxation times of 0.10 s inside, 0.30 s outside in still air and 0.09 s outside in wind, with additional resistance 3ν/d² beside walls at distance d. These uncalibrated drag times replace momentum transport. No wind-driven leakage.

Radiation uses a coarse six-direction view approximation. Each solid face sees only the next facing wall across air along its normal, or black ambient. Two grey faces exchange Stefan–Boltzmann flux using effective emissivity 1/(1/ε₁ + 1/ε₂ − 1). This conserves paired heat but misses oblique view factors, particularly between fins and near the screen.

Iteration logs show maximum unmixed temperature correction, L1 cell energy residual normalised by total W, worst cell continuity error in m³/s, input, removal and percent imbalance. Anderson mixing stabilises nonlinear coupling. A Krylov retry uses a direct factorisation. Acceptance requires correction below 0.03 K, relative residual below 0.001, continuity below 1e−8 m³/s and domain imbalance below 2%. The report independently checks summed surface flux against input. Domain removal includes air boundary transport and outgoing longwave radiation. No momentum residual exists in this reduced model.

## Numerical history

The linked development logs are **simulated failures or interrupted trials**, excluded from the tables. The reproducible runner uses the final settings only.

- [Unmixed baseline](logs/initial-unmixed.log) oscillated at high power. [ILU preconditioner trial](logs/interrupted-ILU.log) was stopped early. Accepted results use sparse direct preconditioning and Anderson mixing.
- [Broad local refinement](logs/attempt-sun2.log) failed at low power and was stopped during the next power. See the separate nested chip refinements below. Grid IDs identify different refinements and do not imply uniform cell size.
- Shade [first grid](logs/attempt-canopy.log), [more damping](logs/attempt-canopy-damped.log) and [longer history](logs/attempt-canopy-mixed.log) missed the temperature criterion for at least one load. The final grid has two equal layers in the assumed 9 mm gap.
- [10 mm fin trial](logs/attempt-fin100.log) stalled at high power. [Longer history](logs/attempt-fin100-mixed.log) was stopped when the high-power correction grew again. The final grid moves the fin-tip edge instead of adding a second edge above the tip. This keeps both fin grids the same cell count.

## Simulated mesh check

| Simulated sun grid | Cells | RK peak °C at assumed 8.4 W | 12.1 W | 16.6 W |
|---|---:|---:|---:|---:|
| Comparison | 30 × 31 × 29 | 89.24 | 102.17 | 116.03 |
| Refined outer air | 39 × 39 × 36 | 89.27 | 102.21 | 116.08 |
| Local chip, walls and gap | 31 × 32 × 34 | 88.10 | 100.25 | 113.18 |
| Further chip and PCB splits | 32 × 33 × 37 | 87.02 | 98.86 | 111.63 |
| Absolute change, last pair in °C | — | 1.09 | 1.39 | 1.55 |

The simulated outer-air comparison alone missed a **2.85 °C** change at high power with local refinement. The final nested pair clears the assumed 2 °C target at each power. The comparison grid still differs from the finest by up to 4.40 °C. Only the baseline was refined. Keep small gains provisional. The worst simulated domain imbalance over all 33 accepted runs was 0.00413%. This checks conservation, not model accuracy.

[Local interactive viewer](index.html) opens directly after downloading this directory with its images and logs. All solver source here is MIT licensed.
