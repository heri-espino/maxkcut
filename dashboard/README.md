# Hyperplane Sweep interactive tutorial

Live site: https://heri-espino.github.io/maxkcut/dashboard/

The page retains the eight-vector, 13-edge synthetic demonstration, rotatable 3D projection, signed cut, tangent controls, exact event intervals and incumbent history. It adds a notation table, the SDP formulation, both arcsine identities, event-angle derivation, complexity, a live correlation example, per-vertex projections, and a complete Python reference implementation. No network access, Plotly, EVA or SDP solver is needed.

## Reproduce and check

From the repository root with Python 3:

```sh
python dashboard/sweep_demo.py
python dashboard/build_dashboard.py
python dashboard/build_dashboard.py --check
```

The toy example asserts 14 → 23, nine intervals, signed-edge/tie handling, and monotone incumbent history. The authoritative page source is `template.html`; `sweep_demo.py` is embedded into the generated `index.html`. Commit all three together. GitHub Pages publishes the standalone index through the existing workflow on main. The tutorial deliberately rescans edges for clarity; `src/maxkcut/eva_direct_rounding.py` is the optimized research implementation. The graph and historical experimental results are unchanged. No new approximation guarantee is claimed.

## Site layout

The tutorial is organized into six hash-addressable chapters: `#demo`, `#math`, `#algorithms`, `#notation`, `#python`, and `#references`. Mathematical subsection links (e.g. `#arcsine`) open the corresponding chapter. The main demo prioritizes angle and acceptance controls; proposal coordinates, vector algebra, and the vertex table are expandable. The illustration and cut chart retain their numerical semantics; only presentation and navigation have changed.

## Algorithm complexity reference

`#algorithms` gives four numbered pseudocode algorithms (random GW, spherical K-MeansNM, incremental single sweep, repeated random sweeps), a per-iteration comparison, an operation-count derivation including the degree-sum argument, and the slower teaching implementation's separate complexity. The production sources are `src/maxkcut/rounding.py`, `src/maxkcut/eva_direct_rounding.py`, and `scripts/experiment033_raw_hyperplane_sweep.py`. Assumes a fixed embedding and prepared sparse graph, with original signed-cut evaluation included. No solver or numerical experiment changes.

## Four-vertex explorer

Live page: https://heri-espino.github.io/maxkcut/dashboard/tetrahedron.html

The standalone `tetrahedron.html` is the original Spanish interactive example with four unit vectors at the vertices of a regular tetrahedron and unit-weight K4. Drag to rotate the separator normal, switch to camera mode to orbit without changing labels, use azimuth/elevation sliders, or select a representative of each of the seven regular cut classes. The three 2–2 cuts have value 4; four 1–3 cuts have value 3. All-positive/all-negative labels are impossible away from boundaries because the vectors sum to zero. The tie convention here is +1 within a numerical tolerance of 1e-9, matching the unified paper's convention; ties are excluded from the visited-cell count. This is an independent teaching example, not a change to the existing eight-vector sweep or research solver.

Run `node dashboard/test_tetrahedron.cjs` for dependency-free regression tests of the inline JavaScript. The existing Pages workflow runs these checks and copies the standalone HTML into the published site. The dashboard navigation link is maintained in the source template and its generated index. No numerical experiments or university runner workloads are required.
