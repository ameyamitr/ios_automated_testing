import importlib.util
from google.adk.tools import FunctionTool

def load_tool(path: str, func_name: str):
    spec = importlib.util.spec_from_file_location(func_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    func = getattr(module, func_name)
    return FunctionTool(func=func)
