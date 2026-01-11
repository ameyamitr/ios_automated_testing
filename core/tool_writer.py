import re
import os

def extract_function_name(code: str) -> str:
    # Remove markdown fences
    code = code.strip()
    code = re.sub(r"^```python\s*", "", code)
    code = re.sub(r"^'''python\s*", "", code)
    code = re.sub(r"^```", "", code)
    code = re.sub(r"^'''", "", code)
    code = re.sub(r"```$", "", code)
    code = re.sub(r"'''$", "", code)

    # Search for first function definition
    match = re.search(r"def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", code)
    if match:
        return match.group(1)
    raise ValueError("❌ Could not extract function name from generated code.")

def is_complete_function(code: str) -> bool:
    # Must contain a function definition and a return statement
    return "def " in code and "return" in code

def clean_code(code: str) -> str:
    # Remove Markdown-style code fences
    # code = code.strip()
    code = re.sub(r"^```python\s*", "", code)
    code = re.sub(r"^'''python\s*", "", code)
    code = re.sub(r"^```", "", code)
    code = re.sub(r"^'''", "", code)
    code = re.sub(r"```$", "", code)
    code = re.sub(r"'''$", "", code)
    
    return code

def write_tool_file(code: str, directory="tools") -> tuple:
    os.makedirs(directory, exist_ok=True)
    code = clean_code(code)
    if not is_complete_function(code):
        print("❌ Incomplete function detected:")
        print(code)
        raise ValueError("Generated code is incomplete.")

    func_name = extract_function_name(code)
    path = os.path.join(directory, f"{func_name}.py")
    with open(path, "w") as f:
        f.write(code)
    return path, func_name




