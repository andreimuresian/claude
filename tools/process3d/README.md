# Istanbul process viewer (phase shifter and termination)
`istanbul_process_3d.html`: offline page that replays the masks one by one (etch / deposition emulator on the mask rectangles), with a movable cut. `overview.png`: four stills. Rebuild with `make.py`.
Mask dimensions read from KLayout screenshots (about +-1 um). TiN and PAD are drawn thicker than real; the cladding is drawn flat over the 275 nm ribs; waveguide bends and gold tapers are omitted.
Confirmed by the user: RT1, FRT/FRR (both etch the buried oxide), 3.6 um cladding everywhere, 1.4 um left under OXV, no silicon undercut.
Deduced, not confirmed: TiN sits on the 1.4 um (cladding deposited in two parts), TiN = TER AND RES, PAD = contact metal, RT2 removes the remaining LN. Unknown: PR1, PRB.
