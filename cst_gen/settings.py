"""
Accuracy / speed profiles and the CST blocks they generate (mesh, boundaries,
background, solver). New designs use these; the verified T-rail design keeps
its own original blocks (model.py).

Where each rule comes from
  [U]   your experience / your verified CST project
  [CST] CST manual (High Frequency Simulation, 2025) or CST defaults
  [P]   physics estimate (stated next to the rule)

  cells across the narrowest gap   [U] min 5-6; your T-rail project used 9.
                                   The gap carries the strongest field: too few
                                   cells there shifts C, hence Z0 and n_RF.
  cells per wavelength (global)    [CST] 15 is a typical default; [U] you used 60.
                                   [P] FIT numerical dispersion: phase-velocity
                                   error ~ (pi/N)^2/6 -> 15: 0.7 %, 20: 0.4 %,
                                   30: 0.2 %, 60: 0.05 % (at F_MAX, worst case).
  energy stop level                [CST] -40 dB ~ 1 % truncation error;
                                   -30 dB ~ 3 % (ripple on S21).  [U] -30 dB is
                                   fine for n, Z, loss; -40 dB for crosstalk.
  cells across thin layers         [P] inside the gap box (slab, rib, cladding):
                                   1 (draft, PBA only), 2 (normal), 3 (accurate).
  mesh ratio limit                 [U] 60 (largest/smallest cell).
  boundaries                       [U] PEC under the substrate (conductive epoxy /
                                   metal chuck), open elsewhere, 0.05 mm air above.
                                   Waveguide ports need open (no added space) z ends.
"""

PROFILES = {
    # cells across the narrowest gap / the thinnest layer in the gap box,
    # cells per wavelength, energy stop level (dB), mesh ratio limit
    "draft":    {"n_gap": 5,  "n_layer": 1, "cpw": 15, "stop_db": -30, "ratio": 60},
    "normal":   {"n_gap": 8,  "n_layer": 2, "cpw": 20, "stop_db": -30, "ratio": 60},
    "accurate": {"n_gap": 12, "n_layer": 3, "cpw": 30, "stop_db": -40, "ratio": 60},
    # coworker's mesh rule: 100 cells/wavelength up to 60 GHz, ratio 100, -35 dB
    "cw":       {"n_gap": 8,  "n_layer": 2, "cpw": 100, "stop_db": -35, "ratio": 100, "fmax": 60.0},
    # convergence check of cw: twice the cells across the gap and the thin LN layers
    "cwx":      {"n_gap": 16, "n_layer": 4, "cpw": 100, "stop_db": -35, "ratio": 100, "fmax": 60.0},
    # cw up to 130 GHz (bond-wire / packaging studies)
    "cw130":    {"n_gap": 8,  "n_layer": 2, "cpw": 100, "stop_db": -35, "ratio": 100, "fmax": 130.0},
}


def profile(name):
    if name not in PROFILES:
        raise SystemExit(f"unknown profile '{name}'. Choose from: {', '.join(PROFILES)}")
    return dict(PROFILES[name], name=name)


def mesh_global(prof):
    """Global hexahedral mesh settings (same keys as your verified project)."""
    cpw, ratio = prof["cpw"], prof["ratio"]
    mc = float(prof.get("maxcell", 0) or 0)          # > 0: absolute max cell (mm), length-independent
    ab, ms = ("1", f"{mc:g}") if mc > 0 else ("0", "0")
    return ("set mesh properties (Hexahedral FIT)", f'''With Mesh
     .MeshType "PBA"
     .SetCreator "High Frequency"
End With
With MeshSettings
     .SetMeshType "Hex"
     .Set "Version", 1%
     'MAX CELL - WAVELENGTH REFINEMENT
     .Set "StepsPerWaveNear", "{cpw}"
     .Set "StepsPerWaveFar", "{cpw}"
     .Set "WavelengthRefinementSameAsNear", "1"
     'MAX CELL - GEOMETRY REFINEMENT
     .Set "StepsPerBoxNear", "{cpw}"
     .Set "StepsPerBoxFar", "{cpw}"
     .Set "MaxStepNear", "{ms}"
     .Set "MaxStepFar", "{ms}"
     .Set "ModelBoxDescrNear", "maxedge"
     .Set "ModelBoxDescrFar", "maxedge"
     .Set "UseMaxStepAbsolute", "{ab}"
     .Set "GeometryRefinementSameAsNear", "1"
     'MIN CELL
     .Set "UseRatioLimitGeometry", "1"
     .Set "RatioLimitGeometry", "{ratio}"
     .Set "MinStepGeometryX", "0"
     .Set "MinStepGeometryY", "0"
     .Set "MinStepGeometryZ", "0"
     .Set "UseSameMinStepGeometryXYZ", "1"
End With
With MeshSettings
     .Set "PlaneMergeVersion", "2"
End With
With MeshSettings
     .SetMeshType "Hex"
     .Set "FaceRefinementType", "NONE"
     .Set "FaceRefinementRatio", "2"
     .Set "FaceRefinementStep", "0"
     .Set "FaceRefinementNSteps", "2"
     .Set "EllipseRefinementType", "NONE"
     .Set "EllipseRefinementRatio", "2"
     .Set "EllipseRefinementStep", "0"
     .Set "EllipseRefinementNSteps", "2"
     .Set "FaceRefinementBufferLines", "3"
     .Set "EdgeRefinementType", "RATIO"
     .Set "EdgeRefinementRatio", "2"
     .Set "EdgeRefinementStep", "0"
     .Set "EdgeRefinementBufferLines", "3"
     .Set "RefineEdgeMaterialGlobal", "0"
     .Set "RefineAxialEdgeGlobal", "0"
     .Set "BufferLinesNear", "3"
     .Set "UseDielectrics", "1"
     .Set "EquilibrateOn", "1"
     .Set "Equilibrate", "1.5"
     .Set "IgnoreThinPanelMaterial", "0"
End With
With MeshSettings
     .SetMeshType "Hex"
     .Set "SnapToAxialEdges", "0"
     .Set "SnapToPlanes", "1"
     .Set "SnapToSpheres", "1"
     .Set "SnapToEllipses", "0"
     .Set "SnapToCylinders", "1"
     .Set "SnapToCylinderCenters", "1"
     .Set "SnapToEllipseCenters", "1"
     .Set "SnapToTori", "1"
     .Set "SnapXYZ" , "1", "1", "1"
End With
With Mesh
     .ConnectivityCheck "True"
     .UsePecEdgeModel "True"
     .PointAccEnhancement "0"
     .TSTVersion "0"
     .PBAVersion "2025053025"
     .SetCADProcessingMethod "MultiThread22", "-1"
     .SetGPUForMatrixCalculationDisabled "False"
End With''')


def local_mesh(group, steps):
    """Local mesh for a group of (excluded) refinement boxes: `steps` cells along x, y, z
    of each box (STEPS_PER_DIM, as in your verified project)."""
    nx, ny, nz = steps
    return (f"set local mesh properties for: {group}", f'''With MeshSettings
     With .ItemMeshSettings ("group${group}")
          .SetMeshType "Hex"
          .Set "ConsiderGlobalEdgeRefinement", 1
          .Set "ConsiderGlobalFaceRefinement", 1
          .Set "ConsiderGlobalMaterialRefinement", 1
          .Set "ConsiderGlobalRefinement", 1
          .Set "ConsiderGlobalSnapping", 1
          .Set "EdgeRefinementApplyBufferInDir", 1, 1, 1
          .Set "EdgeRefinementBufferLines", 3
          .Set "EdgeRefinementRatio", "2"
          .Set "EdgeRefinementRefineInDir", 1, 1, 1
          .Set "EdgeRefinementStep", "0"
          .Set "EdgeRefinementType", "NONE"
          .Set "EllipseRefinementNSteps", 2
          .Set "EllipseRefinementRatio", 2
          .Set "EllipseRefinementStep", 0
          .Set "EllipseRefinementType", "NONE"
          .Set "FaceRefinementBufferLines", 3
          .Set "FaceRefinementNSteps", 2
          .Set "FaceRefinementRatio", 2
          .Set "FaceRefinementStep", 0
          .Set "FaceRefinementType", "NONE"
          .Set "SnappingIntervals", 0, 0, 0
          .Set "SnappingPriority", 0
          .Set "SnapToAxialEdges", 0
          .Set "SnapToCylinderCenters", 1
          .Set "SnapToCylinders", 1
          .Set "SnapToEllipseCenters", 1
          .Set "SnapToEllipses", 0
          .Set "SnapToObjectBoundaries", 0
          .Set "SnapToPlanes", 1
          .Set "SnapToSpheres", 1
          .Set "SnapToTori", 1
          .Set "SnapToVertices", 0
          .Set "SnapXYZ", "1", "1", "1"
          .Set "UseMaterialRefinement", 1
          .Set "UseSnappingPriority", 0
          .Set "VolumeRefinementExtentNumSteps", 3, 3, 3
          .Set "VolumeRefinementExtentStep", 0, 0, 0
          .Set "VolumeRefinementExtentType", "STEPS_PER_DIM"
          .Set "VolumeRefinementExtentValueUseSameXYZ", 1
          .Set "VolumeRefinementNumSteps", "{nx}", "{ny}", "{nz}"
          .Set "VolumeRefinementRatio", "2", "2", "2"
          .Set "VolumeRefinementScopeType", "ALL"
          .Set "VolumeRefinementStep", "0", "0", "0"
          .Set "VolumeRefinementType", "STEPS_PER_DIM"
          .Set "VolumeRefinementValueUseSameXYZ", {1 if nx == ny == nz else 0}
     End With
End With''')


def boundaries(xmin="electric", ysym="none"):
    return ("define boundaries", f'''With Boundary
     .Xmin "{xmin}"
     .Xmax "open"
     .Ymin "open"
     .Ymax "open"
     .Zmin "open"
     .Zmax "open"
     .Xsymmetry "none"
     .Ysymmetry "{ysym}"
     .Zsymmetry "none"
     .ApplyInAllDirections "False"
End With''')


def background(xmax_space):
    """Air above the chip only (as in your project); the background material is vacuum."""
    return ("define background", f'''With Background
     .ResetBackground
     .XminSpace "0.0"
     .XmaxSpace "{xmax_space:.10g}"
     .YminSpace "0.0"
     .YmaxSpace "0.0"
     .ZminSpace "0.0"
     .ZmaxSpace "0.0"
     .ApplyInAllDirections "False"
End With''')


def solver_td(prof):
    return ("define time domain solver parameters", f'''Mesh.SetCreator "High Frequency"

With Solver
     .Method "Hexahedral"
     .CalculationType "TD-S"
     .StimulationPort "All"
     .StimulationMode "All"
     .SteadyStateLimit "{prof["stop_db"]}"
     .MeshAdaption "False"
     .AutoNormImpedance "False"
     .NormingImpedance "50"
     .CalculateModesOnly "False"
     .SParaSymmetry "False"
     .StoreTDResultsInCache  "False"
     .RunDiscretizerOnly "False"
     .FullDeembedding "False"
     .SuperimposePLWExcitation "False"
     .UseSensitivityAnalysis "False"
End With''')


def waveguide_port(num, orientation, xr, yr, z):
    """Waveguide port on a z face of the domain (single mode, normalised to 50 ohm by the solver)."""
    return (f"define port: {num}", f'''With Port
     .Reset
     .PortNumber "{num}"
     .Label ""
     .Folder ""
     .NumberOfModes "1"
     .AdjustPolarization "False"
     .PolarizationAngle "0.0"
     .ReferencePlaneDistance "0"
     .TextSize "50"
     .Coordinates "Free"
     .Orientation "{orientation}"
     .PortOnBound "True"
     .ClipPickedPortToBound "False"
     .Xrange "{xr[0]}", "{xr[1]}"
     .Yrange "{yr[0]}", "{yr[1]}"
     .Zrange "{z}", "{z}"
     .XrangeAdd "0.0", "0.0"
     .YrangeAdd "0.0", "0.0"
     .ZrangeAdd "0.0", "0.0"
     .SingleEnded "False"
     .Create
End With''')
