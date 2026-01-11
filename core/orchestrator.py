"""
iOS Test Orchestrator
Main workflow coordinator for iOS automated testing.
"""

from agents.requirement_parser_agent import parse_requirement, existing_toolregistry, parse_exploratory_requirement
from agents.tool_generator_agent import generate_tool_code
from core.tool_writer import write_tool_file, extract_function_name
from core.tool_loader import load_tool
from core.get_ui_elements import ui_elements
from core.default_prompt import STANDARD_PROMPT_WITHOUT_UI_ELEMENTS, IOS_POPUP_BUTTONS

import asyncio
import os
import time
from appium import webdriver
from appium.webdriver.common.appiumby import AppiumBy

MAX_RETRIES = 3
Toolfolder = "tools"


def monitor_and_click_popups(status_placeholder, driver: webdriver.Remote, duration: int = 2):
    """
    Monitor screen for iOS system popups and click them automatically.

    Args:
        status_placeholder: Streamlit placeholder for status updates
        driver: Appium WebDriver instance
        duration: How long to monitor (seconds)
    """
    print("Monitoring for iOS popups...")
    try:
        start_time = time.time()
        update_status(status_placeholder, f"Monitoring for POP-UPs for {duration} seconds.")

        while time.time() - start_time < duration:
            for button_text in IOS_POPUP_BUTTONS:
                try:
                    # Try accessibility ID first
                    element = driver.find_element(AppiumBy.ACCESSIBILITY_ID, button_text)
                    if element.is_displayed():
                        update_status(status_placeholder, f"Popup found! Clicking '{button_text}'.")
                        element.click()
                        time.sleep(1)
                        break
                except:
                    pass

                try:
                    # Try by name/label
                    element = driver.find_element(AppiumBy.NAME, button_text)
                    if element.is_displayed():
                        update_status(status_placeholder, f"Popup found! Clicking '{button_text}'.")
                        element.click()
                        time.sleep(1)
                        break
                except:
                    pass

            time.sleep(0.5)

        print("Monitoring duration complete.")
        return {"status": "success", "report": f"Monitoring finished after {duration}s."}

    except Exception as e:
        return {"status": "error", "report": f"Error during popup monitoring: {e}"}


def pull_screenshot(driver: webdriver.Remote) -> str | None:
    """
    Capture screenshot from iOS device.

    Args:
        driver: Appium WebDriver instance

    Returns:
        Path to saved screenshot or None
    """
    try:
        timestamp = int(time.time())
        local_path = f"screenshots/screen_{timestamp}.png"
        os.makedirs("screenshots", exist_ok=True)
        driver.get_screenshot_as_file(local_path)
        return local_path
    except Exception as e:
        print(f"Screenshot failed: {e}")
        return None


def detect_popup_like_features(image_path: str) -> bool:
    """
    Use computer vision to detect popup-like features in screenshot.
    """
    import cv2
    img = cv2.imread(image_path)
    if img is None:
        return False
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 100, 200)
    contours, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    popup_like = [cnt for cnt in contours if cv2.contourArea(cnt) > 5000]
    return len(popup_like) > 0


def update_status(status_placeholder, message, color="blue"):
    """Update Streamlit status placeholder."""
    status_placeholder.markdown(
        f"<p style='color:{color}; font-size:18px; font-weight:600;'>{message}</p>",
        unsafe_allow_html=True
    )


def close_app_and_go_home(driver: webdriver.Remote, bundle_id: str):
    """
    Terminate the app and return to home screen.

    Args:
        driver: Appium WebDriver instance
        bundle_id: App bundle ID to terminate
    """
    try:
        driver.terminate_app(bundle_id)
        time.sleep(0.5)
    except:
        pass

    try:
        driver.execute_script('mobile: pressButton', {'name': 'home'})
        time.sleep(1)
    except:
        pass

    print("App closed. Returned to Home screen.")


async def run(context: dict, streamlit_session=None):
    """
    Main orchestration function for iOS testing.

    Args:
        context: Dict containing driver, requirement, bundle_id, etc.
        streamlit_session: Streamlit session for UI updates

    Returns:
        Tuple of (log_data, status)
    """
    exploratory_test = context.get("Exploratory Test", False)
    log_data = ""
    requirement = context["requirement"]
    driver = context["driver"]
    bundle_id = context.get("bundle_id", "com.google.Home")
    status_placeholder = streamlit_session.empty()

    with streamlit_session.spinner("Running automated test... please wait"):
        log_data += "\nAtomic Agent in Action ..."
        update_status(status_placeholder, "Atomic Agent in Action ...")

        # Parse requirement into atomic tasks
        atomic_tasks = await parse_requirement(requirement)
        if atomic_tasks:
            streamlit_session.success("Atomic Tasks: " + ", ".join(atomic_tasks))
        else:
            streamlit_session.error("Atomic Tasks Failed: " + str(atomic_tasks))
            return log_data + "\nAtomic Tasks Failed: " + str(atomic_tasks), "Failed"

        actual_task_length = len(atomic_tasks)

        # Handle exploratory testing
        if exploratory_test:
            exploratory_tasks = await parse_exploratory_requirement(
                requirement,
                user_instructions=context.get("user_exp_requirement")
            )
            if exploratory_tasks:
                atomic_tasks = atomic_tasks + exploratory_tasks
            update_status(status_placeholder, "Exploratory Testing Enabled ...")
            streamlit_session.success("Exploratory Tasks: " + ", ".join(exploratory_tasks))

        # Check for existing tools
        file_paths = None
        if os.path.isdir(Toolfolder):
            text = "Found Existing Tool Registry... Looking for matching tools"
            log_data += f"\n{text}"
            update_status(status_placeholder, text)

            file_paths = "\n".join([
                f for f in os.listdir(Toolfolder)
                if f.endswith(".py") and f != "__pycache__" and os.path.isfile(os.path.join(Toolfolder, f))
            ])

    with streamlit_session.spinner("Executing sub-tasks one by one... please wait"):
        for i, task in enumerate(atomic_tasks):
            if i > actual_task_length - 1:
                streamlit_session.success("Exploratory Testing Started Now")
                actual_task_length = 100

            func_name = "False"

            # Check tool registry
            if file_paths:
                text = f"\nLooking in Existing Tool Registry..."
                log_data += f"\n{text}"
                update_status(status_placeholder, text)
                time.sleep(2.5)

                path, func_name = await existing_toolregistry(task, file_paths)

                if func_name != "False":
                    log_data += f"\nStep {i+1}: Found Existing tool {func_name} for task -> {task}"
                    update_status(status_placeholder, f"\nStep {i+1}: Found Existing tool {func_name} for task -> {task}")
                    tool_func = load_tool(path, func_name).func

                    with open(path, "r", encoding="utf-8") as f:
                        code = f.read()

            # Generate new tool if not found
            if not file_paths or func_name == "False":
                log_data += f"\nStep {i+1}: Generating tool for task -> {task}"
                update_status(status_placeholder, f"\nStep {i+1}: Generating tool for task -> {task}")

                tool_func = None
                original_code = ""
                current_ui_elements = ui_elements(driver)

                # Tool generation loop
                for attempt in range(MAX_RETRIES):
                    fix_prompt = None
                    if attempt > 0:
                        fix_prompt = prompt_prefix + prompt
                    else:
                        prompt = f"""
You are a Python automation assistant. Write a complete Python function that performs this task using Appium WebDriver for iOS.
Consider the provided UI elements DUMP for writing the correct logic.

Strictly, code logic should only execute the below provided task alone, not from the beginning.

Example:
TASK: Navigate to Settings
Expected Result: Code should only tap on Settings, not open the app first

Task: "{task}"

Device Current iOS UI Elements DUMP:
{current_ui_elements}

Requirements:
- The function must be named clearly (e.g., open_google_home_app, tap_devices_tab)
- It must include a full function definition using `def`
- It MUST accept `driver` as the first parameter (Appium WebDriver instance)
- It must return a dict with 'status' and 'report'
- It must be self-contained and executable
- Do NOT include any explanation, markdown, comments, or import statements outside the function
- Only return the raw Python function code - no extra text
- MUST use Appium WebDriver methods (find_element, click, etc.)
- MUST use AppiumBy for locators (ACCESSIBILITY_ID, NAME, XPATH)
- MUST ADD 2 seconds delay for any action
- Make sure function doesn't have any endless loops

Example 1:

Task: Open Google Home app

def open_google_home_app(driver) -> dict:
    import time
    driver.activate_app("com.google.Home")
    time.sleep(2)
    return {{"status": "success", "report": "Google Home app opened."}}

Example 2:

Task: Tap on Devices tab

def tap_devices_tab(driver) -> dict:
    from appium.webdriver.common.appiumby import AppiumBy
    import time

    try:
        element = driver.find_element(AppiumBy.ACCESSIBILITY_ID, "Devices")
        element.click()
        time.sleep(2)
        return {{"status": "success", "report": "Tapped on Devices tab."}}
    except Exception as e:
        return {{"status": "error", "report": f"Failed: {{e}}"}}

Example 3:

Task: Capture and validate image brightness

def validate_brightness(driver) -> dict:
    import cv2
    import time
    import os

    screenshot_path = f"screenshots/screen_{{int(time.time())}}.png"
    os.makedirs("screenshots", exist_ok=True)
    driver.get_screenshot_as_file(screenshot_path)

    image = cv2.imread(screenshot_path)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    brightness = gray.mean()

    return {{"status": "success", "report": f"Brightness: {{brightness:.2f}}"}}
"""
                    try:
                        if fix_prompt:
                            code = await generate_tool_code(fix_prompt)
                        else:
                            code = await generate_tool_code(prompt)
                        original_code = code
                        path, func_name = write_tool_file(code)
                        tool_func = load_tool(path, func_name).func
                        break
                    except Exception as e:
                        log_data += f"\nTool generation failed (attempt {attempt+1}): {e}"
                        update_status(status_placeholder, f"Tool generation failed (attempt {attempt+1}): {e}")
                        prompt_prefix = f"""The following tool failed with this error: "{e}"

Here is the original function:
{code}

Please rewrite the function to fix the issue. Only return the updated function code.
"""
                        if attempt == MAX_RETRIES - 1:
                            print("Max retries reached. Halting.")
                            return log_data + "\nMax retries reached. Halting.", "Failed"

                # Tool execution loop
                for attempt in range(MAX_RETRIES):
                    try:
                        result = ""
                        original_code = code

                        if attempt > 0:
                            updated_code = await generate_tool_code(fix_prompt)
                            original_code = updated_code
                            path, func_name = write_tool_file(original_code)
                            tool_func = load_tool(path, func_name).func

                        monitor_and_click_popups(status_placeholder, driver)

                        # Execute tool with driver
                        result = tool_func(driver)
                        log_data += f"\nTool Response for '{task}':\n{result}"
                        update_status(status_placeholder, f"\nTool Response for '{task}':\n{result}")

                        if "error" in result.get("status", "").lower():
                            log_data += f"\nTool result failed. Attempting to regenerate..."
                            update_status(status_placeholder, "Tool result failed. Attempting to regenerate...")
                            current_ui_elements = ui_elements(driver)

                            fix_prompt = f"""
The following tool failed with this error response: "{result}"

Here is the original function:
{original_code}

iOS Current UI Elements Dump:
{current_ui_elements}

{STANDARD_PROMPT_WITHOUT_UI_ELEMENTS}
"""
                            updated_code = await generate_tool_code(fix_prompt)
                            original_code = updated_code
                            path, func_name = write_tool_file(updated_code)
                            tool_func = load_tool(path, func_name).func
                            continue
                        else:
                            streamlit_session.success(
                                f"Tool executed {result['status']} with output: {result['report']}"
                            )
                            log_data += f"\nLooking for popups to proceed further..."
                            update_status(status_placeholder, "Looking for popups to proceed further...")

                            image_path = pull_screenshot(driver)
                            if image_path and detect_popup_like_features(image_path):
                                log_data += f"\nPopup-like features detected. Handling..."
                                update_status(status_placeholder, "Popup-like features detected. Handling...")
                                result = monitor_and_click_popups(status_placeholder, driver)
                                log_data += f"\nPopup handler result: {result}"
                                update_status(status_placeholder, f"Popup handler result: {result}")
                            break

                    except Exception as e:
                        streamlit_session.error(f"Tool execution crashed: {e}")
                        log_data += f"\nTool execution failed: {e}"
                        update_status(status_placeholder, "Tool execution failed. Attempting to regenerate...")
                        current_ui_elements = ui_elements(driver)

                        fix_prompt = f"""
Your role is to fix the error for the provided code without changing the function name.
Make sure to only change the logic where the error occurred with a different approach.

Error: "{e}"

Here is the original function:
{original_code}

iOS Current UI Elements Dump:
{current_ui_elements}

Return only the updated code and nothing else.
"""
                        if attempt == MAX_RETRIES - 1:
                            log_data += "\nMax retries reached. Halting."
                            update_status(status_placeholder, "Max retries reached. Halting.")
                            return log_data, "Failed"
                        continue

        # Cleanup
        close_app_and_go_home(driver, bundle_id)

    return log_data, "Success"
