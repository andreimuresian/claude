# CST Studio Suite 2025 – High Frequency Simulation (user manual, text copy)

`cst_hf_simulation.txt` is the text extracted (pdftotext -layout) from the user's
"CST Studio Suite - High Frequency Simulation" PDF (120 pages). It is a GUI-level manual:
workflow tutorial (ch. 2), solver overview (ch. 3), port types (line ~4246),
acceleration features (line ~4733). It holds no VBA/macro reference; for VBA,
see the online help ("Macro Language Documentation").

Notes relevant to our TFLN line work:
- Discrete face ports: lumped element across a face; accurate when the port is
  < lambda/10; fringing at the transition (port geometry differs from the line).
- Waveguide ports: the most accurate; 2D eigenmode of the line cross-section,
  so they give the line impedance and n_eff directly and are matched to the mode.
