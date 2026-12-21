"""
Thin, defensive wrapper around CST's COM interface (win32com), the same route
as the original working script. A FakeCST with the same methods lets the
whole run be rehearsed without CST (python run.py --dry-run).
"""
import cmath


def call(obj, name, *args):
    """Call a COM method by name (late binding needs it flagged as a method)."""
    if hasattr(obj, "_FlagAsMethod"):
        obj._FlagAsMethod(name)
    return getattr(obj, name)(*args)


def sub(obj, name):
    """Get a VBA object such as mws.Solver or mws.Solid."""
    return getattr(obj, name)


def connect(dry=False):
    if dry:
        return FakeApp()
    import win32com.client                      # pywin32, already in WinPython
    return win32com.client.Dispatch("CSTStudio.Application")


# --------------------------------------------------------------- fake CST
class _Result1D:
    def __init__(self, k):
        self.k = k

    def GetArray(self, what):
        f = [i * 0.08 for i in range(1001)]
        if what == "x":
            return f
        s = [(0.1 if self.k in ("1,1", "2,2") else 0.9) * cmath.exp(-1j * 0.05 * x) for x in f]
        return [z.real for z in s] if what == "yre" else [z.imag for z in s]


class _Obj:
    """Generic fake VBA object: records calls, returns benign values."""
    def __init__(self, name, owner):
        self._n, self._o = name, owner

    def __getattr__(self, meth):
        def f(*a):
            self._o.log.append(f"{self._n}.{meth}{a}")
            if self._n == "Solid" and meth == "DoesExist":
                return a[0] in self._o.replay.S
            if self._n == "Solid" and meth == "GetNumberOfShapes":
                return len(self._o.replay.S)
            if self._n == "Solid" and meth == "GetNameOfShapeFromIndex":
                return list(self._o.replay.S)[a[0]]
            if self._n == "Solid" and meth == "GetMaterialNameForShape":
                return self._o.replay.S[a[0]]["mat"]
            if self._n == "Solid" and meth == "GetVolume":
                from check import solid_volume
                return solid_volume(self._o.replay, a[0])
            if self._n == "Solver" and meth == "Start":
                return 1
            if self._n == "Solver" and meth == "GetTotalSimulationTime":
                return 1234.0
            if self._n == "Mesh" and meth in ("GetMinimumEdgeLength", "GetMaximumEdgeLength"):
                raise AttributeError(meth)          # unknown in the fake; optional in run.py
            if self._n == "Mesh" and meth == "GetNumberOfMeshCells":
                return 12_345_678
            if self._n == "ResultTree" and meth == "GetResultIDsFromTreeItem":
                return ["3D:RunID:0"]
            if self._n == "ResultTree" and meth == "GetResultFromTreeItem":
                return _Result1D(a[0].split("S")[-1])
            return True
        return f


class FakeProject:
    def __init__(self):
        from check import Replay
        self.params, self.log = {}, []
        self.replay = Replay(self.params)
        self.Solid, self.Solver = _Obj("Solid", self), _Obj("Solver", self)
        self.Mesh, self.ResultTree = _Obj("Mesh", self), _Obj("ResultTree", self)
        self.TOUCHSTONE = _Obj("TOUCHSTONE", self)

    def StoreParameter(self, name, expr):
        from expr import ev
        self.params[name] = ev(expr, self.params)
        return True

    def RestoreDoubleParameter(self, name):
        return self.params[name]

    def AddToHistory(self, caption, code):
        n = len(self.replay.errors)
        self.replay.run_block(caption, code)
        if len(self.replay.errors) > n:
            raise RuntimeError(self.replay.errors[-1])
        return True

    def SaveAs(self, path, include_results):
        self.log.append(f"SaveAs {path}")
        return True

    def Save(self):
        return True

    def Quit(self):
        return True


class FakeApp:
    def SetQuietMode(self, flag):
        return True

    def NewMWS(self):
        return FakeProject()

    def OpenFile(self, path):
        return True

    def Active3D(self):
        return FakeProject()
