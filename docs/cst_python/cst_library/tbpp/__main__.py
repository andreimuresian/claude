# Copyright 1998-2023 Dassault Systemes Deutschland GmbH.

import cst.interface.current_project as cp # this is supposed to move to cst.interface.current_project
import argparse
import sys
import importlib.util
import importlib.machinery
from .data_types import DefineParameters, EvaluateParameters

def load_module(file_name : str, module_name : str):
    importlib.machinery.SOURCE_SUFFIXES.append('.rtpy')
    spec = importlib.util.spec_from_file_location(module_name, file_name)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module

    spec.loader.exec_module(module)
    return module


parser = argparse.ArgumentParser(description="Command module used internally by CST Studio Suite to perform template based post-processing")
parser.add_argument("rtpy_module_path")
args = parser.parse_args()

tbpp_module = load_module(args.rtpy_module_path, "tbpp_user_mod")

app = cp.caller_app

argdict = cp.caller_app._get_tbpp_startup_info()

if argdict["create"]:
    script_settings : dict = {}
else:
    script_settings : dict = argdict["script_settings"]
output_dict = {}

if argdict["op"] == "define":
    def_pars = DefineParameters(name=argdict["name"], create=argdict["create"], name_changed=argdict["name_changed"])
    ret_define = tbpp_module.define(def_pars, script_settings)
    template_name : str = def_pars.name
elif argdict["op"] == "evaluate_multiple":
    ret_gen = tbpp_module.evaluate_multiple(EvaluateParameters(name=argdict["name"], result_id=argdict["result_id"]), script_settings)
    for tup in ret_gen:
        app.ProcessResult(tup[1], tup[0], argdict["args"])
        if app.GetTemplateAborted():
            app.ReportWarningToWindow("Template evaluation was aborted by user.")
            break
elif argdict["op"] == "evaluate":
    ret_eval = tbpp_module.evaluate(EvaluateParameters(name=argdict["name"], result_id=argdict["result_id"]), script_settings)
    app.ProcessResult(ret_eval, argdict["name"], argdict["args"])

output_dict["script_settings"] = script_settings

if argdict["op"] == "define":
    output_dict["define_succeeded"] : bool = ret_define is not None
    output_dict["template_name"] : str = template_name
    if ret_define:
        output_dict["result_type"] : str = ret_define.result_type
        output_dict["eval_type"] : str = ret_define.eval_type

# Note that this should be the last call in this module, since the calling process will stop listening for requests
# when the result info was set
cp.caller_app._set_tbpp_result_info(output_dict)
