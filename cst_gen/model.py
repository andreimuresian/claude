"""
The model as an ordered list of CST history blocks: (caption, VBA code).

Every block reproduces, command for command, the history of the verified
CST 2025 project (T-rail CPW on TFLN). Differences from that history:
  * a Units block is added first (mm / GHz / ns);
  * the number of Boolean 'insert' blocks follows N_CELL (it was fixed at 15);
  * port coordinates are computed from the parameters (they were hard-coded);
  * the three successive local-mesh edits are merged into their final state.
"""
from expr import evaluate_all

C = "component1"


def _f(v):
    return f"{v:.10g}"


# ---------------------------------------------------------------- helpers
def brick(name, material, xr, yr, zr):
    return (f"define brick: {C}:{name}", f'''With Brick
     .Reset
     .Name "{name}"
     .Component "{C}"
     .Material "{material}"
     .Xrange "{xr[0]}", "{xr[1]}"
     .Yrange "{yr[0]}", "{yr[1]}"
     .Zrange "{zr[0]}", "{zr[1]}"
     .Create
End With''')


def translate(solid, vec, copy=False, reps="1"):
    if copy:
        extra = f'''     .MultipleObjects "True"
     .GroupObjects "False"
     .Repetitions "{reps}"
     .MultipleSelection "False"
     .Destination ""
     .Material "" '''
    else:
        extra = f'''     .MultipleObjects "False"
     .GroupObjects "False"
     .Repetitions "{reps}"
     .MultipleSelection "False" '''
    return (f"transform: translate {C}:{solid}", f'''With Transform
     .Reset
     .Name "{C}:{solid}"
     .Vector "{vec[0]}", "{vec[1]}", "{vec[2]}"
     .UsePickedPoints "False"
     .InvertPickedPoints "False"
{extra}
     .AutoDestination "True"
     .Transform "Shape", "Translate"
End With''')


def mirror_copy_y(solid):
    """Mirror copy about the plane y = 0 of the active WCS."""
    return (f"transform: mirror {C}:{solid}", f'''With Transform
     .Reset
     .Name "{C}:{solid}"
     .Origin "Free"
     .Center "0", "0", "0"
     .PlaneNormal "0", "1", "0"
     .MultipleObjects "True"
     .GroupObjects "False"
     .Repetitions "1"
     .MultipleSelection "False"
     .Destination ""
     .Material ""
     .AutoDestination "True"
     .Transform "Shape", "Mirror"
End With''')


def change_material(solid, mat):
    return (f"change material: {C}:{solid} to: {mat}", f'Solid.ChangeMaterial "{C}:{solid}", "{mat}"')


def add(a, b):
    return (f"boolean add shapes: {C}:{a}, {C}:{b}", f'Solid.Add "{C}:{a}", "{C}:{b}"')


def insert(a, b):
    return (f"boolean insert shapes: {C}:{a}, {C}:{b}", f'''With Solid
     .Version 10
     .Insert "{C}:{a}", "{C}:{b}"
     .Version 1
End With''')


def move_wcs(x, y, z):
    return ("move wcs", f'WCS.MoveWCS "local", "{x}", "{y}", "{z}"')


def clear_picks():
    return ("clear picks", "Pick.ClearAllPicks")


# ---------------------------------------------------------- fixed blocks
UNITS = ("define units", '''With Units
     .SetUnit "Length", "mm"
     .SetUnit "Frequency", "GHz"
     .SetUnit "Time", "ns"
     .SetUnit "Temperature", "degC"
End With''')

MAT_SILICON = ("define material: Silicon (lossy)", '''With Material
     .Reset
     .Name "Silicon (lossy)"
     .Folder ""
     .FrqType "all"
     .Type "Normal"
     .SetMaterialUnit "GHz", "mm"
     .Epsilon "11.9"
     .Mu "1.0"
     .Kappa "2.5e-004"
     .TanD "0.00"
     .TanDFreq "0.0"
     .TanDGiven "False"
     .TanDModel "ConstTanD"
     .KappaM "0.0"
     .TanDM "0.0"
     .TanDMFreq "0.0"
     .TanDMGiven "False"
     .TanDMModel "ConstKappa"
     .DispModelEps "None"
     .DispModelMu "None"
     .DispersiveFittingSchemeEps "General 1st"
     .DispersiveFittingSchemeMu "General 1st"
     .UseGeneralDispersionEps "False"
     .UseGeneralDispersionMu "False"
     .Rho "2330.0"
     .ThermalType "Normal"
     .ThermalConductivity "148"
     .SpecificHeat "700", "J/K/kg"
     .SetActiveMaterial "all"
     .MechanicsType "Isotropic"
     .YoungsModulus "112"
     .PoissonsRatio "0.28"
     .ThermalExpansionRate "5.1"
     .Colour "0.94", "0.82", "0.76"
     .Wireframe "False"
     .Transparency "0"
     .Create
End With''')

MAT_GOLD = ("define material: Gold", '''With Material
     .Reset
     .Name "Gold"
     .Folder ""
     .FrqType "static"
     .Type "Normal"
     .SetMaterialUnit "Hz", "mm"
     .Epsilon "1"
     .Mu "1.0"
     .Kappa "4.561e+007"
     .TanD "0.0"
     .TanDFreq "0.0"
     .TanDGiven "False"
     .TanDModel "ConstTanD"
     .KappaM "0"
     .TanDM "0.0"
     .TanDMFreq "0.0"
     .TanDMGiven "False"
     .TanDMModel "ConstTanD"
     .DispModelEps "None"
     .DispModelMu "None"
     .DispersiveFittingSchemeEps "General 1st"
     .DispersiveFittingSchemeMu "General 1st"
     .UseGeneralDispersionEps "False"
     .UseGeneralDispersionMu "False"
     .FrqType "all"
     .Type "Lossy metal"
     .MaterialUnit "Frequency", "GHz"
     .MaterialUnit "Geometry", "mm"
     .MaterialUnit "Time", "s"
     .MaterialUnit "Temperature", "Kelvin"
     .Mu "1.0"
     .Sigma "4.561e+007"
     .Rho "19320.0"
     .ThermalType "Normal"
     .ThermalConductivity "314.0"
     .SpecificHeat "130", "J/K/kg"
     .MetabolicRate "0"
     .BloodFlow "0"
     .VoxelConvection "0"
     .MechanicsType "Isotropic"
     .YoungsModulus "78"
     .PoissonsRatio "0.42"
     .ThermalExpansionRate "14"
     .ReferenceCoordSystem "Global"
     .CoordSystemType "Cartesian"
     .NLAnisotropy "False"
     .NLAStackingFactor "1"
     .NLADirectionX "1"
     .NLADirectionY "0"
     .NLADirectionZ "0"
     .Colour "1", "1", "0"
     .Wireframe "False"
     .Reflection "False"
     .Allowoutline "True"
     .Transparentoutline "False"
     .Transparency "0"
     .Create
End With''')

_DIEL_COMMON_HEAD = '''     .Folder ""
     .Rho "0"
     .ThermalType "Normal"
     .ThermalConductivity "0"
     .SpecificHeat "0", "J/K/kg"
     .DynamicViscosity "0"
     .UseEmissivity "True"
     .Emissivity "0"
     .MetabolicRate "0.0"
     .VoxelConvection "0.0"
     .BloodFlow "0"
     .MechanicsType "Unused"
     .SolarRadiationAbsorptionType "Opaque"
     .Absorptance "0.0"
     .UseSemiTransparencyCalculator "False"
     .SolarRadTransmittance "0.0"
     .SolarRadReflectance "0.0"
     .SolarRadSpecimenThickness "0.0"
     .SolarRadRefractiveIndex "1.0"
     .SolarRadAbsorptionCoefficient "0.0"
     .IntrinsicCarrierDensityModel "none"
     .FrqType "all"'''

MAT_SIO2 = ("define material: SIO2", f'''With Material
     .Reset
     .Name "SIO2"
{_DIEL_COMMON_HEAD}
     .Type "Normal"
     .MaterialUnit "Frequency", "GHz"
     .MaterialUnit "Geometry", "mm"
     .MaterialUnit "Time", "ns"
     .MaterialUnit "Temperature", "degC"
     .Epsilon "3.9"
     .Mu "1"
     .Sigma "0"
     .TanD "0.0"
     .TanDFreq "0.0"
     .TanDGiven "False"
     .TanDModel "ConstTanD"
     .SetConstTanDStrategyEps "AutomaticOrder"
     .ConstTanDModelOrderEps "3"
     .DjordjevicSarkarUpperFreqEps "0"
     .SetElParametricConductivity "False"
     .ReferenceCoordSystem "Global"
     .CoordSystemType "Cartesian"
     .SigmaM "0"
     .TanDM "0.0"
     .TanDMFreq "0.0"
     .TanDMGiven "False"
     .TanDMModel "ConstTanD"
     .SetConstTanDStrategyMu "AutomaticOrder"
     .ConstTanDModelOrderMu "3"
     .DjordjevicSarkarUpperFreqMu "0"
     .SetMagParametricConductivity "False"
     .DispModelEps  "None"
     .DispModelMu "None"
     .DispersiveFittingSchemeEps "Nth Order"
     .MaximalOrderNthModelFitEps "10"
     .ErrorLimitNthModelFitEps "0.1"
     .UseOnlyDataInSimFreqRangeNthModelEps "False"
     .DispersiveFittingSchemeMu "Nth Order"
     .MaximalOrderNthModelFitMu "10"
     .ErrorLimitNthModelFitMu "0.1"
     .UseOnlyDataInSimFreqRangeNthModelMu "False"
     .UseGeneralDispersionEps "False"
     .UseGeneralDispersionMu "False"
     .NLAnisotropy "False"
     .NLAStackingFactor "1"
     .NLADirectionX "1"
     .NLADirectionY "0"
     .NLADirectionZ "0"
     .Colour "0", "1", "1"
     .Wireframe "False"
     .Reflection "False"
     .Allowoutline "True"
     .Transparentoutline "False"
     .Transparency "0"
     .Create
End With''')

MAT_LN = ("define material: LN", f'''With Material
     .Reset
     .Name "LN"
{_DIEL_COMMON_HEAD}
     .Type "Anisotropic"
     .MaterialUnit "Frequency", "GHz"
     .MaterialUnit "Geometry", "mm"
     .MaterialUnit "Time", "ns"
     .MaterialUnit "Temperature", "degC"
     .EpsilonX "43"
     .EpsilonY "28"
     .EpsilonZ "43"
     .MuX "1"
     .MuY "1"
     .MuZ "1"
     .SigmaX "0"
     .SigmaY "0"
     .SigmaZ "0"
     .TanDX "0.0"
     .TanDY "0.0"
     .TanDZ "0.0"
     .TanDFreq "0.0"
     .TanDGiven "False"
     .TanDModel "ConstTanD"
     .SetConstTanDStrategyEps "AutomaticOrder"
     .ConstTanDModelOrderEpsX "3"
     .ConstTanDModelOrderEpsY "3"
     .ConstTanDModelOrderEpsZ "3"
     .DjordjevicSarkarUpperFreqEps "0"
     .SetElParametricConductivity "False"
     .ReferenceCoordSystem "Global"
     .CoordSystemType "Cartesian"
     .SigmaMX "0"
     .SigmaMY "0"
     .SigmaMZ "0"
     .TanDMX "0.0"
     .TanDMY "0.0"
     .TanDMZ "0.0"
     .TanDMFreq "0.0"
     .TanDMGiven "False"
     .TanDMModel "ConstTanD"
     .SetConstTanDStrategyMu "AutomaticOrder"
     .ConstTanDModelOrderMuX "3"
     .ConstTanDModelOrderMuY "3"
     .ConstTanDModelOrderMuZ "3"
     .DjordjevicSarkarUpperFreqMu "0"
     .SetMagParametricConductivity "False"
     .DispModelEps "None"
     .DispModelMu "None"
     .DispersiveFittingSchemeEps "Nth Order"
     .MaximalOrderNthModelFitEps "10"
     .ErrorLimitNthModelFitEps "0.1"
     .UseOnlyDataInSimFreqRangeNthModelEps "False"
     .DispersiveFittingSchemeMu "Nth Order"
     .MaximalOrderNthModelFitMu "10"
     .ErrorLimitNthModelFitMu "0.1"
     .UseOnlyDataInSimFreqRangeNthModelMu "False"
     .UseGeneralDispersionEps "False"
     .UseGeneralDispersionMu "False"
     .NLAnisotropy "False"
     .NLAStackingFactor "1"
     .NLADirectionX "1"
     .NLADirectionY "0"
     .NLADirectionZ "0"
     .Colour "0", "0", "1"
     .Wireframe "False"
     .Reflection "False"
     .Allowoutline "True"
     .Transparentoutline "False"
     .Transparency "0"
     .Create
End With''')

BOUNDARIES = ("define boundaries", '''With Boundary
     .Xmin "electric"
     .Xmax "open"
     .Ymin "open"
     .Ymax "open"
     .Zmin "open"
     .Zmax "open"
     .Xsymmetry "none"
     .Ysymmetry "none"
     .Zsymmetry "none"
     .ApplyInAllDirections "False"
End With''')

MESH_GLOBAL = ("set mesh properties (Hexahedral FIT)", '''With Mesh
     .MeshType "PBA"
     .SetCreator "High Frequency"
End With
With MeshSettings
     .SetMeshType "Hex"
     .Set "Version", 1%
     'MAX CELL - WAVELENGTH REFINEMENT
     .Set "StepsPerWaveNear", "60"
     .Set "StepsPerWaveFar", "60"
     .Set "WavelengthRefinementSameAsNear", "1"
     'MAX CELL - GEOMETRY REFINEMENT
     .Set "StepsPerBoxNear", "60"
     .Set "StepsPerBoxFar", "60"
     .Set "MaxStepNear", "0"
     .Set "MaxStepFar", "0"
     .Set "ModelBoxDescrNear", "maxedge"
     .Set "ModelBoxDescrFar", "maxedge"
     .Set "UseMaxStepAbsolute", "0"
     .Set "GeometryRefinementSameAsNear", "1"
     'MIN CELL
     .Set "UseRatioLimitGeometry", "1"
     .Set "RatioLimitGeometry", "60"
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

BACKGROUND = ("define background", '''With Background
     .ResetBackground
     .XminSpace "0.0"
     .XmaxSpace "0.05"
     .YminSpace "0.0"
     .YmaxSpace "0.0"
     .ZminSpace "0.0"
     .ZmaxSpace "0.0"
     .ApplyInAllDirections "False"
End With

With Material
     .Reset
     .Rho "0"
     .ThermalType "Normal"
     .ThermalConductivity "0"
     .SpecificHeat "0", "J/K/kg"
     .DynamicViscosity "0"
     .UseEmissivity "True"
     .Emissivity "0"
     .MetabolicRate "0.0"
     .VoxelConvection "0.0"
     .BloodFlow "0"
     .MechanicsType "Unused"
     .SolarRadiationAbsorptionType "Opaque"
     .Absorptance "0.0"
     .UseSemiTransparencyCalculator "False"
     .SolarRadTransmittance "0.0"
     .SolarRadReflectance "0.0"
     .SolarRadSpecimenThickness "0.0"
     .SolarRadRefractiveIndex "1.0"
     .SolarRadAbsorptionCoefficient "0.0"
     .FrqType "all"
     .Type "Normal"
     .MaterialUnit "Frequency", "Hz"
     .MaterialUnit "Geometry", "m"
     .MaterialUnit "Time", "s"
     .MaterialUnit "Temperature", "K"
     .Epsilon "1.0"
     .Mu "1.0"
     .Sigma "0"
     .TanD "0.0"
     .TanDFreq "0.0"
     .TanDGiven "False"
     .TanDModel "ConstSigma"
     .SetConstTanDStrategyEps "AutomaticOrder"
     .ConstTanDModelOrderEps "3"
     .DjordjevicSarkarUpperFreqEps "0"
     .SetElParametricConductivity "False"
     .ReferenceCoordSystem "Global"
     .CoordSystemType "Cartesian"
     .SigmaM "0"
     .TanDM "0.0"
     .TanDMFreq "0.0"
     .TanDMGiven "False"
     .TanDMModel "ConstSigma"
     .SetConstTanDStrategyMu "AutomaticOrder"
     .ConstTanDModelOrderMu "3"
     .DjordjevicSarkarUpperFreqMu "0"
     .SetMagParametricConductivity "False"
     .DispModelEps  "None"
     .DispModelMu "None"
     .DispersiveFittingSchemeEps "Nth Order"
     .MaximalOrderNthModelFitEps "10"
     .ErrorLimitNthModelFitEps "0.1"
     .UseOnlyDataInSimFreqRangeNthModelEps "False"
     .DispersiveFittingSchemeMu "Nth Order"
     .MaximalOrderNthModelFitMu "10"
     .ErrorLimitNthModelFitMu "0.1"
     .UseOnlyDataInSimFreqRangeNthModelMu "False"
     .UseGeneralDispersionEps "False"
     .UseGeneralDispersionMu "False"
     .NLAnisotropy "False"
     .NLAStackingFactor "1"
     .NLADirectionX "1"
     .NLADirectionY "0"
     .NLADirectionZ "0"
     .Colour "0.6", "0.6", "0.6"
     .Wireframe "False"
     .Reflection "False"
     .Allowoutline "True"
     .Transparentoutline "False"
     .Transparency "0"
     .ChangeBackgroundMaterial
End With''')

LOCAL_MESH = ("set local mesh properties for: meshgroup1", '''With MeshSettings
     With .ItemMeshSettings ("group$meshgroup1")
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
          .Set "VolumeRefinementNumSteps", "9", "9", "9"
          .Set "VolumeRefinementRatio", "2", "2", "2"
          .Set "VolumeRefinementScopeType", "ALL"
          .Set "VolumeRefinementStep", "0", "0", "0"
          .Set "VolumeRefinementType", "STEPS_PER_DIM"
          .Set "VolumeRefinementValueUseSameXYZ", 1
     End With
End With''')

SOLVER_TD = ("define time domain solver parameters", '''Mesh.SetCreator "High Frequency"

With Solver
     .Method "Hexahedral"
     .CalculationType "TD-S"
     .StimulationPort "All"
     .StimulationMode "All"
     .SteadyStateLimit "-40"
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

SOLVER_ACCEL = ("define time domain solver acceleration", '''With Solver
     .UseParallelization "True"
     .MaximumNumberOfThreads "1024"
     .MaximumNumberOfCPUDevices "2"
     .RemoteCalculation "False"
     .UseDistributedComputing "False"
     .MaxNumberOfDistributedComputingPorts "64"
     .DistributeMatrixCalculation "True"
     .MPIParallelization "False"
     .AutomaticMPI "False"
     .ConsiderOnly0D1DResultsForMPI "False"
     .HardwareAcceleration "False"
     .MaximumNumberOfGPUs "1"
End With
UseDistributedComputingForParameters "False"
MaxNumberOfDistributedComputingParameters "2"
UseDistributedComputingMemorySetting "False"
MinDistributedComputingMemoryLimit "0"
UseDistributedComputingSharedDirectory "False"
OnlyConsider0D1DResultsForDC "False"''')


def discrete_face_port(num, rect, p1, p2):
    """Port between edges 3 and 1 of the sheet `rect`; p1/p2 = edge centres (mm)."""
    picks = [("pick edge", f'Pick.PickEdgeFromId "{C}:{rect}", "3", "3"'),
             ("pick edge", f'Pick.PickEdgeFromId "{C}:{rect}", "1", "1"')]
    port = (f"define discrete face port: {num}", f'''With DiscreteFacePort
     .Reset
     .PortNumber "{num}"
     .Type "SParameter"
     .Label ""
     .Folder ""
     .Impedance "50.0"
     .VoltageAmplitude "1.0"
     .CurrentAmplitude "1.0"
     .Monitor "True"
     .CenterEdge "True"
     .SetP1 "True", "{_f(p1[0])}", "{_f(p1[1])}", "{_f(p1[2])}"
     .SetP2 "True", "{_f(p2[0])}", "{_f(p2[1])}", "{_f(p2[2])}"
     .LocalCoordinates "False"
     .InvertDirection "False"
     .UseProjection "False"
     .ReverseProjection "False"
     .FaceType "Linear"
     .Create
End With''')
    return picks + [port]


# ------------------------------------------------------------- the model
def build_history(params, sim):
    """Return the ordered list of (caption, vba) history blocks."""
    v = evaluate_all(params)
    n_cell = round(v["N_CELL"])
    if abs(v["N_CELL"] - n_cell) > 1e-9 or n_cell < 0:
        raise ValueError(f"N_CELL must be a non-negative integer, got {v['N_CELL']}")

    H = [UNITS, ("new component: component1", f'Component.New "{C}"')]

    # layer stack and electrodes (all PEC first, materials changed later, as in the original)
    H += [
        brick("SI", "PEC", ("-SI_H-BOX_H-SLAB_H", "-BOX_H-SLAB_H"), ("-DEV_W/2", "DEV_W/2"), ("-L_OFF", "DEV_L+L_OFF")),
        brick("SIO2 BOX", "PEC", ("-BOX_H-SLAB_H", "-SLAB_H"), ("-DEV_W/2", "DEV_W/2"), ("0", "DEV_L")),
        brick("SLAB", "PEC", ("-SLAB_H", "0"), ("-DEV_W/2", "DEV_W/2"), ("0", "DEV_L")),
        brick("EL WS", "PEC", ("0", "MTX"), ("-WS/2", "WS/2"), ("0", "EL_L")),
        brick("EL WG", "PEC", ("0", "MTX"), ("-WG/2", "WG/2"), ("0", "EL_L")),
        translate("EL WG", ("0", "WG/2+WS/2+GAP", "0")),
        clear_picks(),
        mirror_copy_y("EL WG"),                                   # -> EL WG_1
        brick("SIO2 CAP", "PEC", ("0", "CAP_H"), ("-CAP_W/2", "CAP_W/2"), ("0", "EL_L")),
        translate("SIO2 CAP", ("0", "(WS+GAP)/2", "0")),
        mirror_copy_y("SIO2 CAP"),                                # -> SIO2 CAP_1
        MAT_SILICON, MAT_GOLD,
        change_material("EL WG", "Gold"), change_material("EL WG_1", "Gold"),
        change_material("EL WS", "Gold"), change_material("SI", "Silicon (lossy)"),
        MAT_SIO2,
        change_material("SIO2 BOX", "SIO2"), change_material("SIO2 CAP", "SIO2"),
        change_material("SIO2 CAP_1", "SIO2"),
        MAT_LN,
        change_material("SLAB", "LN"),
    ]

    # PEC bridges (zero-thickness sheets) and port sheets at z = 0, copied to z = EL_L
    H += [
        brick("PEC BRIDGE LAT", "PEC", ("MTX", "MTX + 15/1000"), ("-WG/2", "WG/2"), ("0", "0")),
        translate("PEC BRIDGE LAT", ("0", "WG/2+WS/2+GAP", "0")),
        mirror_copy_y("PEC BRIDGE LAT"),                          # -> PEC BRIDGE LAT_1
        brick("PEC BRIDGE CENTRAL", "PEC", ("MTX+5/1000", "MTX+15/1000"), ("-(WS)/2-GAP", "(WS)/2+GAP"), ("0", "0")),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT"),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT_1"),
        translate("PEC BRIDGE CENTRAL", ("0", "0", "EL_L"), copy=True),   # -> PEC BRIDGE CENTRAL_1
        ("define frequency range", f'Solver.FrequencyRange "{_f(sim["F_MIN"])}", "{_f(sim["F_MAX"])}"'),
        brick("PORT RECT", "Vacuum", ("MTX", "MTX+5/1000"), ("-WS/2", "WS/2"), ("0", "0")),
        translate("PORT RECT", ("0", "0", "EL_L"), copy=True),            # -> PORT RECT_1
        BOUNDARIES,
    ]

    # shift the whole line by -BEND_RADIUS in y
    for s in ["EL WG", "EL WG_1", "EL WS", "PEC BRIDGE CENTRAL", "PEC BRIDGE CENTRAL_1",
              "PORT RECT", "PORT RECT_1", "SIO2 CAP", "SIO2 CAP_1"]:
        H.append(translate(s, ("0", "-BEND_RADIUS", "0")))
    H += [clear_picks(), MESH_GLOBAL, BACKGROUND]

    # T-notch: built in a local WCS at the inner edge of the +y ground, cell centre z = PITCH/2
    H += [
        ("activate local coordinates", 'WCS.ActivateWCS "local"'),
        move_wcs("0.0", "-BEND_RADIUS", "0.0"),
        move_wcs("0.0", "0.0", "PITCH/2"),
        move_wcs("0.0", "WS/2+GAP", "0.0"),
        brick("TEE", "Vacuum", ("0", "MTX"), ("0", "W1"), ("-L1/2", "L1/2")),
        move_wcs("0.0", "W1", "0.0"),
        brick("TEE2", "Vacuum", ("0", "MTX"), ("0", "W2"), ("-L2/2", "L2/2")),
        add("TEE", "TEE2"),
        move_wcs("0.0", "-W1-GAP-WS/2", "0.0"),               # back to the line centre
        mirror_copy_y("TEE"),                                  # -> TEE_1 (other ground)
        clear_picks(),
        ("activate global coordinates", 'WCS.ActivateWCS "global"'),
        translate("TEE", ("0", "0", "PITCH"), copy=True, reps="N_CELL"),     # -> TEE_2 .. TEE_{N+1}
        translate("TEE_1", ("0", "0", "PITCH"), copy=True, reps="N_CELL"),   # -> TEE_1_1 .. TEE_1_N
    ]
    # cut the notches out of the grounds (copy names follow CST's rule: first free _k suffix)
    H += [insert("EL WG", "TEE")] + [insert("EL WG", f"TEE_{k}") for k in range(2, n_cell + 2)]
    H += [insert("EL WG_1", "TEE_1")] + [insert("EL WG_1", f"TEE_1_{k}") for k in range(1, n_cell + 1)]

    # mesh-refinement boxes in the gaps (excluded from simulation)
    H += [
        ("activate local coordinates", 'WCS.ActivateWCS "local"'),
        move_wcs("0.0", "0.0", "-PITCH/2"),
        brick("MESH RECT", "Vacuum", ("0", "MTX"), ("-GAP/2", "GAP/2"), ("0", "EL_L")),
        translate("MESH RECT", ("0", "GAP/2+WS/2", "0")),
        mirror_copy_y("MESH RECT"),                            # -> MESH RECT_1
        ("create group: meshgroup1", 'Group.Add "meshgroup1", "mesh"'),
        LOCAL_MESH,
        ('add items to group: "meshgroup1"',
         f'Group.AddItem "solid${C}:MESH RECT", "meshgroup1"\nGroup.AddItem "solid${C}:MESH RECT_1", "meshgroup1"'),
        ('add items to group: "Excluded from Simulation"',
         f'Group.AddItem "solid${C}:MESH RECT", "Excluded from Simulation"\n'
         f'Group.AddItem "solid${C}:MESH RECT_1", "Excluded from Simulation"'),
        ("activate global coordinates", 'WCS.ActivateWCS "global"'),
    ]

    # discrete face ports on the port sheets (signal top -> bridge), z = 0 and z = EL_L
    y0 = -v["BEND_RADIUS"]
    xa, xb = v["MTX"], v["MTX"] + 5 / 1000
    H += discrete_face_port(1, "PORT RECT", (xa, y0, 0.0), (xb, y0, 0.0))
    H += discrete_face_port(2, "PORT RECT_1", (xa, y0, v["EL_L"]), (xb, y0, v["EL_L"]))

    H += [SOLVER_TD, SOLVER_ACCEL, ("change solver type", 'ChangeSolverType "HF Time Domain"')]
    return H


def expected_solids(params):
    """Names (component:solid) that must exist after the build."""
    n = round(evaluate_all(params)["N_CELL"])
    s = ["SI", "SIO2 BOX", "SLAB", "EL WS", "EL WG", "EL WG_1", "SIO2 CAP", "SIO2 CAP_1",
         "PEC BRIDGE CENTRAL", "PEC BRIDGE CENTRAL_1", "PORT RECT", "PORT RECT_1",
         "TEE", "TEE_1", "MESH RECT", "MESH RECT_1"]
    s += [f"TEE_{k}" for k in range(2, n + 2)] + [f"TEE_1_{k}" for k in range(1, n + 1)]
    return [f"{C}:{x}" for x in s]
