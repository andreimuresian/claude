# Lisboa v0, 6LS0001: median D1 and D2 lines

`make_average_lines.py` (repository folder `6IS0001` = wafer 6LS0001, buffer-less design).

* Per device: ABCD de-embedding into alpha(f), beta(f), Zc(f) per unit length, at every measured frequency.
* Median over the devices at each frequency (alpha, beta, Re Zc, Im Zc separately), rebuilt as a uniform 8 mm line,
  written as s2p on the measurement grid (0.04-60 GHz, 1601 points, 50 ohm).
* D1: 13 devices (field 10 left out: byte-identical to field 9). D2: 14 devices. No 6LS0001 device is shorted.
* Field 12 (lowest n_m and bandwidth on both lines) is kept: the median is insensitive to one device.
* Check: `average_check.png` (median line inside the device spread), `average_summary.csv` (|S21|, alpha, n_m, Zc at
  10, 40, 60 GHz). Above 60 GHz everything is extrapolated by the MZM Studio fits.
