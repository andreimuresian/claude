# RF chain components (copies used by the MZM Studio RF chain window)

| File | Block | Data | Origin |
|---|---|---|---|
| U10-CH1A.s4p | cable & board | measured | `T:\\Personal_Folders\\Bernardi\\CDM simualtion model\\Electrical chain` |
| FLEX100.s4p | FPC | simulated (CST) | `T:\\...\\Components Touchstone files\\FPC` |
| dB_SC2018-23-S008_condition1_HFSSDesign1.s16p | package (ports 1-4 = one channel) | simulated (HFSS) | `T:\\...\\Kyocera` |
| U1_Ch3_..._VGC_00_Pking_0_..._T35C.s4p | Renesas RG8G71474C driver | measured (Keysight N5245B) | `T:\\...\\Renesas\\RG8G71474C\\AFR_01092024_TComp000` |
| MAOM_25407_MaxGain_MaxPeaking_T90C.s4p | MACOM MAOM-25407 driver | simulated (ADS SP block) | `T:\\Personal_Folders\\Martellosio\\MACOM_DRIVER\\RE__follow-up_driver_per_applicazioni_1.6T` |
| Lisbon_6LS0001_D1_field0.s2p | MZM line (Lisbon 6LS0001 D1, field 0; 8 mm assumed) | measured | `S:\\Compott\\Testing\\RF TEST PROBE\\LISBONA\\6LS0001\\D1\\0.s2p` |
| Cordoba_TP2L1_EO_Rl70.s3p | old EO 3-port (common mode = ideal short; not used) | - | `T:\\...\\04_Cordoba_TP2RFL_EO_vs_RL` |

Port maps (in P, in N, out P, out N): cable & board 1,3,2,4; FPC 1,2,4,3; package 1,2,3,4; Renesas 1,3,4,2; MACOM 1,3,2,4.
The two drivers differ: with input P on port 1, the output in phase with it is port 4 (Renesas) or port 2 (MACOM).

## Measured data: averaging instead of the notebook's vector fit
The original notebook vector-fitted the measured blocks (driver 5+7 poles, cable & board 7+8 poles after delay
extraction). On these files the fit is not usable:
- cable & board: relative rms error 21-23 % (with or without noise averaging), pole relocation not converged;
- Renesas driver: a pole narrower than two raw frequency steps (a spike between measured points).
Measured blocks are therefore averaged in frequency (complex S-parameters, 0.3 GHz, after removing the pure delay)
and splined: causal, noise reduced, magnitude and phase consistent.
