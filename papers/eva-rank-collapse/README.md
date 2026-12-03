# EVA rank collapse on a signed Petersen graph

Short technical note derived from the interactive tutorial. The source explains great-circle geometry, EVA fixed points, SDP dual slack and complementary slackness, local out-of-plane curvature, and numerical limitations. It uses the unchanged signed ten-vertex graph and normalized positive-uniform initialization, seed 2026.

Reproduce with Python, NumPy and Matplotlib: `python reproduce.py`, then `latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex`. The script writes the CSV, JSON and figure used by the manuscript. Numerical checks are floating-point, not rigorous interval certificates.

The paper publication workflow builds all four manuscript wrappers (including the historical E025 and seven-method drafts), checks their citations and references, and runs the seven-method provenance verifier. The older manuscripts retain their existing provisional status. No large numerical experiment, university runner or archived result is modified.
