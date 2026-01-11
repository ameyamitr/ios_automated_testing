"""
iOS Automated Testing Dashboard
Streamlit UI for AI-powered iOS application testing.
"""

import streamlit as st
import subprocess
import time
import asyncio
import sys
import os
from openpyxl import Workbook, load_workbook

from core.orchestrator import run
from core.ios_device import get_connected_ios_devices, create_appium_driver


# Session state initialization
if "log_text" not in st.session_state:
    st.session_state.log_text = "Test"
if "run_test" not in st.session_state:
    st.session_state.run_test = False
if "ex_test" not in st.session_state:
    st.session_state.ex_test = False
if "reset_flag" not in st.session_state:
    st.session_state.reset_flag = False
if "context" not in st.session_state:
    st.session_state.context = ""
if "driver" not in st.session_state:
    st.session_state.driver = None
if "appium_running" not in st.session_state:
    st.session_state.appium_running = False

# Handle reset
if st.session_state.reset_flag:
    st.session_state.run_test = False
    st.session_state.reset_flag = False
    st.rerun()


def get_base64(bin_file):
    import base64
    with open(bin_file, 'rb') as f:
        data = f.read()
    return base64.b64encode(data).decode()


def check_appium_server():
    """Check if Appium server is running."""
    try:
        import requests
        response = requests.get("http://127.0.0.1:4723/status", timeout=2)
        return response.status_code == 200
    except:
        return False


def start_appium_server():
    """Start Appium server in background."""
    try:
        subprocess.Popen(
            ["appium", "--relaxed-security"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        time.sleep(3)
        return check_appium_server()
    except Exception as e:
        st.error(f"Failed to start Appium: {e}")
        return False


def main(context: dict):
    """Execute the test with given context."""
    st.session_state.context = context
    log_data, status = asyncio.run(run(st.session_state.context, streamlit_session=st))
    print("Test completed!")
    return log_data, status


# Page configuration
st.set_page_config(page_title="iOS Automated Testing", layout="wide")

st.markdown(
    "<h1 style='text-align: center;'>iOS Automated Testing Dashboard</h1>",
    unsafe_allow_html=True
)

# Sidebar: Device Configuration
st.sidebar.header("Device Configuration")

# Check Appium status
appium_status = check_appium_server()
if appium_status:
    st.sidebar.success("Appium Server: Running")
else:
    st.sidebar.warning("Appium Server: Not Running")
    if st.sidebar.button("Start Appium Server"):
        with st.spinner("Starting Appium..."):
            if start_appium_server():
                st.sidebar.success("Appium started!")
                st.rerun()
            else:
                st.sidebar.error("Failed to start Appium. Please start manually: `appium`")

# Refresh devices button
if st.sidebar.button("Refresh Devices"):
    st.session_state.devices = get_connected_ios_devices()

# Get devices
devices = st.session_state.get("devices", get_connected_ios_devices())

if devices:
    device_options = {f"{d['name']} ({d['ios_version']})": d['udid'] for d in devices}
    selected_device_name = st.sidebar.selectbox("Select Device", options=list(device_options.keys()))
    selected_udid = device_options.get(selected_device_name)
else:
    st.sidebar.warning("No iOS devices connected")
    selected_udid = None

# Bundle ID input
st.sidebar.header("App Configuration")
bundle_id = st.sidebar.text_input(
    "Bundle ID",
    value="com.google.Home",
    help="Bundle ID of the app to test (e.g., com.google.Home)"
)

# Common bundle IDs
common_apps = {
    "Google Home": "com.google.Home",
    "Settings": "com.apple.Preferences",
    "Safari": "com.apple.mobilesafari",
    "Camera": "com.apple.camera",
    "Photos": "com.apple.mobileslideshow",
}

selected_app = st.sidebar.selectbox(
    "Quick Select App",
    options=["Custom"] + list(common_apps.keys())
)

if selected_app != "Custom":
    bundle_id = common_apps[selected_app]
    st.sidebar.info(f"Bundle ID: {bundle_id}")

# LLM Configuration
st.sidebar.header("LLM Configuration")
model = st.sidebar.selectbox("Model", ["Google Gemini", "OpenAI GPT-4", "Claude", "Local LLM"])
api_key = st.sidebar.text_input("API Key", type="password", value="")

# Exploratory testing toggle
exploratory_test = st.sidebar.checkbox("Exploratory Testing", key="ex_test")

if exploratory_test:
    user_exp_requirement = st.sidebar.text_area(
        "Exploratory Testing Instructions",
        placeholder="Example: Focus on navigation flow, test edge cases...",
        value="",
        height=100,
    )
else:
    user_exp_requirement = None

# WebDriverAgent Configuration
st.sidebar.header("WebDriverAgent")
wda_bundle_id = st.sidebar.text_input(
    "WDA Bundle ID",
    value="com.eximietas.wda.runner",
    help="Bundle ID used when signing WebDriverAgent in Xcode"
)

# Main Screen: Test Mode Selection
st.header("Test Mode Selection")

test_mode = st.radio(
    "Choose how you want to provide test requirements:",
    ["Manual Testing", "Upload Test Suite"],
    index=None
)

if test_mode == "Upload Test Suite":
    st.header("Upload Test Suite for Batch Execution")

    uploaded_file = st.file_uploader("Upload Test Suite File", type=["xlsx"])
    excel_requirements = []

    if uploaded_file is not None:
        import pandas as pd
        df = pd.read_excel(uploaded_file)

        target_column = st.selectbox("Select Test Suite Column", df.columns)

        if st.button("Load Requirements"):
            excel_requirements = df[target_column].dropna().tolist()
            st.success(f"Loaded {len(excel_requirements)} requirements.")
            st.session_state["excel_requirements"] = excel_requirements

requirement = ""  # Initialize requirement variable

if test_mode == "Manual Testing":
    st.header("Test Requirement")

    requirement = st.text_area(
        "Enter the requirement or scenario to be tested on the device:",
        placeholder="Example: Open Google Home app and navigate to the Devices tab...",
        value="Open Google Home app and check if all devices are visible",
        height=100,
    )

st.markdown("---")

# Delete Tool Registry option
run_test = st.checkbox("Delete Tool Registry", key="run_test")

if st.session_state.run_test:
    st.sidebar.info("Deleting Tool Registry")
    import shutil
    if os.path.exists("tools"):
        shutil.rmtree("tools")
    st.success("Successfully deleted Tool Registry!")
    time.sleep(2)
    st.session_state.reset_flag = True
    st.rerun()


def append_result(requirement, log_text, status, FILE_PATH="Results.xlsx"):
    """Append test result to Excel file."""
    if not os.path.exists(FILE_PATH):
        wb = Workbook()
        ws = wb.active
        ws.append(["Requirement", "Log", "Status"])
        wb.save(FILE_PATH)

    wb = load_workbook(FILE_PATH)
    ws = wb.active
    ws.append([requirement, log_text, status])
    wb.save(FILE_PATH)


# Start Test button
if st.button("Start Test"):
    # Validation
    if not selected_udid:
        st.error("No device selected. Please connect an iOS device.")
    elif not appium_status:
        st.error("Appium server is not running. Please start it first.")
    elif not bundle_id:
        st.error("Please enter a Bundle ID.")
    else:
        # Create Appium driver
        try:
            with st.spinner("Connecting to device..."):
                driver = create_appium_driver(
                    udid=selected_udid,
                    bundle_id=bundle_id,
                    wda_bundle_id=wda_bundle_id
                )
                st.session_state.driver = driver
                st.success(f"Connected to {selected_device_name}")
        except Exception as e:
            st.error(f"Failed to connect to device: {e}")
            st.info("Make sure WebDriverAgent is installed and trusted on your device.")
            driver = None

        if driver:
            # Batch execution from Excel
            if "excel_requirements" in st.session_state and st.session_state["excel_requirements"]:
                st.success(f"Starting Batch Execution on {selected_device_name}...")
                req_list = st.session_state["excel_requirements"]

                for idx, req in enumerate(req_list, start=1):
                    st.info(f"Running Test {idx}/{len(req_list)}: {req}")

                    context = {
                        "driver": driver,
                        "bundle_id": bundle_id,
                        "model": model,
                        "api_key": api_key,
                        "requirement": req,
                        "Exploratory Test": exploratory_test,
                        "user_exp_requirement": user_exp_requirement
                    }

                    log_data, status = main(context)
                    st.success(f"Completed Test {idx}")
                    append_result(req, log_data, status)

                st.success("Test Suite requirements executed!")
                st.session_state["excel_requirements"] = []

            # Single requirement test (Manual Testing mode)
            else:
                if test_mode != "Manual Testing":
                    st.warning("Please select Manual Testing or upload a test suite.")
                elif not requirement.strip():
                    st.warning("Please enter a test requirement.")
                else:
                    context = {
                        "driver": driver,
                        "bundle_id": bundle_id,
                        "model": model,
                        "api_key": api_key,
                        "requirement": requirement.strip(),
                        "Exploratory Test": exploratory_test,
                        "user_exp_requirement": user_exp_requirement
                    }

                    st.success(f"Test started on {selected_device_name}")
                    log_data, status = main(context)
                    append_result(requirement, log_data, status)
                    st.success(f"Test Completed on {selected_device_name}")

            # Cleanup driver
            try:
                driver.quit()
                st.session_state.driver = None
            except:
                pass

# Footer
st.markdown("---")
st.markdown(
    "<p style='text-align: center; color: gray;'>iOS Automated Testing - Powered by AI</p>",
    unsafe_allow_html=True
)
