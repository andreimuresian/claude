# CST Studio Suite 2025 – Getting Started (text copy)

`cst_getting_started.txt` is the text extracted (pdftotext -layout) from the
"CST Studio Suite - Getting Started" PDF (72 pages). GUI-level guide; it has no VBA
syntax (see the online "Macro Language Documentation").

Useful sections (line numbers in the text file):
- Apply Geometric Transformations: ~1210 (copies get the extensions _1, _2, ...: ~1287)
- Working coordinate system (WCS): ~1688–1780
- The History List / History Tree: ~1785
- Curves, splines: ~2030
- Bond Wire Creation: ~2058 — types Spline / JEDEC4 / JEDEC5 (Spline: the position of the
  maximum can be set); Radius (thin-wire model) or Solid wire model with a material;
  termination Natural / Rounded / Extended (Extended: the wire is extended toward the plane it
  ends on, for an optimal connection).

Used by: cst_gen/design_mzm6b.py (bond wires: Spline, Extended, solid gold).
