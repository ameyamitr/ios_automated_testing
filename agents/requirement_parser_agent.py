from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
import ast
import os


def clean_code(code: str) -> str:
    # Remove Markdown-style code fences
    # code = code.strip()
    import re
    code = re.sub(r"^```python\s*", "", code)
    code = re.sub(r"^'''python\s*", "", code)
    code = re.sub(r"^```", "", code)
    code = re.sub(r"^'''", "", code)
    code = re.sub(r"```$", "", code)
    code = re.sub(r"'''$", "", code)
    
    return code

async def parse_requirement(requirement: str) -> list:
    agent = Agent(
        model=LiteLlm(model="openai/gpt-4o"),
        name="parser_agent",
        instruction="Break down user requirements into atomic tasks. Return a valid Python list of strings.",
        tools=[]
    )

    session_service = InMemorySessionService()
    await session_service.create_session(app_name="parser", user_id="user1234", session_id="parser001")

    runner = Runner(agent=agent, app_name="parser", session_service=session_service)
    prompt = f"""
Understand and Break this requirement into atomic tasks. Return a valid Python list of strings — no Markdown, no numbering, no extra text.

Instructions:
    - Strictly make sure to provide atleast one atomic task, If Requirement is provided make sure to provide sub tasks also.
    - If user asked for Validation then Make sure to do Validation only once dont repeat like Checking once and validating once.
    - Also Make sure to combine pulling the latest image using adb and type of validating the image quality as one atomic task. (simillarly any other dependency tasks should be combined to one atomic task)
    - For your Information Device is already connected to the system so dont worry about it just start directly with the application tasks.
    - Make sure there are no duplicate tasks which does the same process again in atomic tasks (should be unique atomic tasks)
    - Only perform Validation if specificly asked in requirement.
    - Make sure to understand the provided Requirement and map it to the Modes that can help to perform task if not specifically mentioned in the requirement (look at Example 2 below)

Requirement: "{requirement}"

Example:
    - Capture image in Portrait Mode
Atomic Tasks: 
    1. Open Camera application
    2. Set Camera mode to PORTRAIT and capture Image (If its mode selection and capture then it you should create a one atomic task wich capture image with mode change, dont divide it as seperate tasks)

Example 2:
    - Capture image with WB and Shutter speed 200
Atomic Tasks: 
    1. Open Camera application
    2. Capture an Image by Set Camera mode to PRO and Change the WB and Shutter Speed 200

Example 2 Assumption: WB and Shutter speed available only in PRO mode so there should be a task for to set to PRO mode

Example 3:
    - Capture image in BURST mode
Atomic Tasks: 
    1. Open Camera application
    2. Hold camera capture button for 2 seconds to Capture Burst images

Example 3 Assumption: There is no specific mode like Burst so usually people hold capture button to capture images in burst mode

"""
    content = types.Content(role='user', parts=[types.Part(text=prompt)])
    events = runner.run(user_id="user1234", session_id="parser001", new_message=content)

    for event in events:
        if event.is_final_response():
            raw = event.content.parts[0].text.strip()
            try:
                return ast.literal_eval(raw)
            except Exception as e:
                print("❌ Failed to parse task list:", e)
                return []


async def parse_exploratory_requirement(requirement: str, user_instructions=None) -> list:
    agent = Agent(
        model=LiteLlm(model="openai/gpt-4o"),
        name="parser_agent",
        instruction="Bring up possible exploratory test cases for the given requirement. Return a valid Python list of strings.",
        tools=[]
    )

    session_service = InMemorySessionService()
    await session_service.create_session(app_name="parser", user_id="user1234", session_id="parser001")

    runner = Runner(agent=agent, app_name="parser", session_service=session_service)
    prompt = f"""
You are an expert exploratory test engineer.

Input:
A single test requirement.

Task:
Return ONLY five or less simple exploratory test cases for the given requirement. Keep Unique Test cases ONLY and make sure its only related to the provided input requirement.
Test cases should represent direct action not the scenario to be tested. e.g: Capture Image and Validate for blurrness.
Strictly follow the user instructions for generating exploratory test cases if provided. if NONE provided use your intelligence to generate that fits the provided requirement.
FYI, each task will be later be accomplished by using adb and uiautomator2 so keep the tasks simple and easily understandable
Dont extrapolate same tasks if its being done and already listed.
Dont Consider the environment conditions and things out of Software control.

User Instructions:
{user_instructions}

Rules:
- Output MUST be a list format.
- Use square brackets [ ].
- Each exploratory test must be a string element in the list.
- One exploratory test per list item.
- Do NOT include explanations, headings, or any extra text.
- Do NOT repeat the requirement.
- Focus on variations, edge cases, environment conditions, user behavior, and failure scenarios.
- Keep each test concise and exploratory (not step-by-step).

Input Requirement:
{requirement}

Output Example:
[
  "Exploratory test case 1",
  "Exploratory test case 2",
  "Exploratory test case 3"
]


"""
    content = types.Content(role='user', parts=[types.Part(text=prompt)])
    events = runner.run(user_id="user1234", session_id="parser001", new_message=content)

    for event in events:
        if event.is_final_response():
            raw = event.content.parts[0].text.strip()
            try:
                return ast.literal_eval(raw)
            except Exception as e:
                print("❌ Failed to parse task list:", e)
                return []


async def existing_toolregistry(task: str, tool_registry: str, directory="tools") -> tuple:
    agent = Agent(
        model=LiteLlm(model="openai/gpt-4o"),
        name="parser_agent",
        instruction="Analyze the Existing toolregistry and return only one tool name in list of one single string only if it can fullfill the provided task",
        tools=[]
    )

    session_service = InMemorySessionService()
    await session_service.create_session(app_name="toolreg", user_id="user1234", session_id="toolreg001")

    runner = Runner(agent=agent, app_name="toolreg", session_service=session_service)
    prompt = f"""
Analyze the provided tool registry tool names and provided Task and return only one single tool name in python list of one single string only if it matches mostly and aptly and only if it is 100% fullfill the provided task. Return a valid Python list of one single string — no Markdown, no numbering, no extra text.
Dont make assumptions if its not mentioned in the tool names that it can perform the task. Dont Assume things doesnt match.

Task: "{task}"

Tool Registry: "{tool_registry}"
"""
    content = types.Content(role='user', parts=[types.Part(text=prompt)])
    events = runner.run(user_id="user1234", session_id="toolreg001", new_message=content)

    for event in events:
        if event.is_final_response():
            raw = event.content.parts[0].text.strip()
            raw = clean_code(raw)
            try:
                if len(ast.literal_eval(raw))>0:
                    path = os.path.join(directory, f"{ast.literal_eval(raw)[0]}")
                    return path, ast.literal_eval(raw)[0][:-3]
                else:
                    return "False", "False"
            except Exception as e:
                print("❌ Failed to parse task list:", e)
                raise ValueError("Tool Registry Failed to Find the ") 
