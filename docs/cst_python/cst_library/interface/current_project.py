# Copyright 1998-2024 Dassault Systemes Deutschland GmbH.

# this module is supposed to move into cst.interface

from cst.interface import DesignEnvironment as _DesignEnvironment
import os as _os


def _wait_for_debugger_to_attach(mode: str):
    import tkinter as tk
    from tkinter import ttk
    from tkinter import messagebox
    import sys

    root = tk.Tk()
    root.title("CST STUDIO SUITE")
    mode_stringvar = tk.StringVar()
    mode_stringvar.set(mode)
    b = ttk.Button(root, text="Continue without debugging", command=root.destroy)
    b.pack(side=tk.BOTTOM, padx=10, pady=10, anchor="e")
    ttk.Label(root, image="::tk::icons::information").pack(side=tk.LEFT, anchor="n", expand=False, pady=5, padx=5)
    lbl = ttk.Label(root, text=f"Waiting for Python Debugger to attach. (PID: {_os.getpid()})")
    lbl.pack(side=tk.TOP, fill=tk.X, padx=5, pady=2, anchor="w")
    c = ttk.Checkbutton(
        root, text="Break when debugger is attached", variable=mode_stringvar, onvalue="wait_and_break", offvalue="wait"
    )
    c.pack(padx=10, pady=2, anchor="w")

    root.minsize(350, 100)
    _root_killed = False
    _try_to_break = False

    def kill_window_if_debugger_attached():
        nonlocal _root_killed
        nonlocal _try_to_break
        if _root_killed:
            return
        if "pydevd" not in sys.modules:
            root.after(300, kill_window_if_debugger_attached)
        else:
            import pydevd

            if not pydevd.get_global_debugger() or not pydevd.get_global_debugger().ready_to_run:
                root.after(300, kill_window_if_debugger_attached)
            else:
                if not _root_killed:
                    root.destroy()
                    _root_killed = True
                    _try_to_break = True

    root.after(300, kill_window_if_debugger_attached)

    root.mainloop()
    _root_killed = True
    if _try_to_break and mode_stringvar.get() == "wait_and_break":
        breakpoint()


_debug_mode = _os.getenv("CST_WAIT_FOR_PYTHON_DEBUG", "")
if _debug_mode == "wait" or _debug_mode == "wait_and_break":
    _wait_for_debugger_to_attach(_debug_mode)

try:
    _pid = int(_os.environ["CST_STUDIO_PID"])
    _active_project = _os.environ["CST_ACTIVE_PROJECT"]
    _calling_app = _os.environ["CST_CALLING_APP"]
except Exception as e:
    raise RuntimeError("Error in setting current_project: Environment variables not set up correctly. " + str(e))

try:
    _DesignEnvironment = _DesignEnvironment.connect(_pid)
    assert _DesignEnvironment.is_connected()
except Exception as e:
    raise RuntimeError(
        f"Error in setting current_project: Could not connect to running CST Design Environment (PID: {_pid}). " + str(e)
    )

try:
    _prj = _DesignEnvironment.get_open_project(_active_project)
except Exception as e:
    raise RuntimeError(f"Error in setting current_project: Could not connect to open project {_active_project}:" + str(e))

model3d = _prj.model3d
schematic = _prj.schematic
filename = _prj.filename
folder = _prj.folder

try:
    if _calling_app == "Modeler":
        caller_app = model3d
        assert caller_app
    if _calling_app == "Schematic":
        caller_app = schematic
        assert caller_app
except Exception as e:
    raise RuntimeError("Error in setting current_project: Could not set caller app. " + str(e))

__all__ = ["model3d", "schematic", "caller_app"]
