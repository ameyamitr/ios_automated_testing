"""
iOS Device Interface Module
Handles device detection, Appium driver management, and iOS-specific operations.
"""

import subprocess
import os
import time
from typing import Optional, List, Dict
from appium import webdriver
from appium.options.ios import XCUITestOptions


def get_connected_ios_devices() -> List[Dict[str, str]]:
    """
    Get list of connected iOS devices using tidevice.
    Returns list of dicts with udid, name, and ios_version.
    """
    try:
        result = subprocess.run(
            ["tidevice", "list", "--json"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            import json
            devices = json.loads(result.stdout)
            return [
                {
                    "udid": d.get("udid", ""),
                    "name": d.get("name", "Unknown"),
                    "ios_version": d.get("productVersion", ""),
                    "model": d.get("marketName", d.get("productType", ""))
                }
                for d in devices
            ]
    except Exception as e:
        print(f"Error getting devices: {e}")

    # Fallback to non-JSON parsing
    try:
        result = subprocess.run(["tidevice", "list"], capture_output=True, text=True)
        lines = result.stdout.strip().split("\n")[1:]  # Skip header
        devices = []
        for line in lines:
            parts = line.split()
            if len(parts) >= 2:
                devices.append({
                    "udid": parts[0],
                    "name": " ".join(parts[2:-2]) if len(parts) > 4 else parts[1],
                    "ios_version": parts[-2] if len(parts) > 3 else "",
                    "model": ""
                })
        return devices
    except Exception as e:
        print(f"Error parsing device list: {e}")
        return []


def create_appium_driver(
    udid: str,
    bundle_id: str,
    appium_server_url: str = "http://127.0.0.1:4723",
    wda_bundle_id: str = "com.eximietas.wda.runner"
) -> webdriver.Remote:
    """
    Create and return an Appium driver for iOS automation.

    Args:
        udid: Device UDID
        bundle_id: Bundle ID of the app to test (e.g., 'com.google.Home')
        appium_server_url: Appium server URL
        wda_bundle_id: WebDriverAgent bundle ID

    Returns:
        Appium WebDriver instance
    """
    options = XCUITestOptions()
    options.platform_name = "iOS"
    options.automation_name = "XCUITest"
    options.udid = udid
    options.bundle_id = bundle_id

    # WebDriverAgent configuration
    options.set_capability("wdaLaunchTimeout", 240000)
    options.set_capability("wdaConnectionTimeout", 240000)
    options.set_capability("wdaStartupRetries", 4)
    options.set_capability("wdaStartupRetryInterval", 20000)

    # Let Appium manage WDA - don't use preinstalled/prebuilt
    options.set_capability("useNewWDA", False)
    options.set_capability("usePrebuiltWDA", False)
    options.set_capability("usePreinstalledWDA", False)

    # Use derived data path from successful build
    options.set_capability("derivedDataPath", "/Users/ameyamitragotri/Library/Developer/Xcode/DerivedData/WebDriverAgent-hbvhmchfrlfythbhsvpbrpsmcldb")

    # Signing configuration
    options.set_capability("xcodeOrgId", "25K7CB4K67")
    options.set_capability("xcodeSigningId", "Apple Development")

    # WDA local port
    options.set_capability("wdaLocalPort", 8100)

    # Don't reset app state
    options.no_reset = True

    driver = webdriver.Remote(appium_server_url, options=options)
    return driver


def launch_app(driver: webdriver.Remote, bundle_id: str) -> Dict[str, str]:
    """
    Launch an app by bundle ID.

    Args:
        driver: Appium driver instance
        bundle_id: App bundle ID

    Returns:
        Status dict
    """
    try:
        driver.activate_app(bundle_id)
        time.sleep(2)  # Wait for app to launch
        return {"status": "success", "report": f"App {bundle_id} launched."}
    except Exception as e:
        return {"status": "error", "report": f"Failed to launch app: {e}"}


def terminate_app(driver: webdriver.Remote, bundle_id: str) -> Dict[str, str]:
    """
    Terminate an app by bundle ID.
    """
    try:
        driver.terminate_app(bundle_id)
        return {"status": "success", "report": f"App {bundle_id} terminated."}
    except Exception as e:
        return {"status": "error", "report": f"Failed to terminate app: {e}"}


def capture_screenshot(driver: webdriver.Remote, save_dir: str = "screenshots") -> Optional[str]:
    """
    Capture a screenshot from the device.

    Args:
        driver: Appium driver instance
        save_dir: Directory to save screenshots

    Returns:
        Path to saved screenshot or None
    """
    try:
        os.makedirs(save_dir, exist_ok=True)
        timestamp = int(time.time())
        filepath = os.path.join(save_dir, f"screen_{timestamp}.png")
        driver.get_screenshot_as_file(filepath)
        return filepath
    except Exception as e:
        print(f"Screenshot failed: {e}")
        return None


def go_home(driver: webdriver.Remote) -> Dict[str, str]:
    """
    Press the home button to go to home screen.
    """
    try:
        driver.execute_script('mobile: pressButton', {'name': 'home'})
        time.sleep(1)
        return {"status": "success", "report": "Returned to home screen."}
    except Exception as e:
        return {"status": "error", "report": f"Failed to go home: {e}"}


def get_app_state(driver: webdriver.Remote, bundle_id: str) -> int:
    """
    Get the state of an app.

    Returns:
        0: Not installed
        1: Not running
        2: Running in background
        3: Running in background (suspended)
        4: Running in foreground
    """
    try:
        return driver.query_app_state(bundle_id)
    except Exception:
        return 0


def click_element_by_accessibility_id(driver: webdriver.Remote, accessibility_id: str) -> Dict[str, str]:
    """
    Click an element by its accessibility ID.
    """
    from appium.webdriver.common.appiumby import AppiumBy
    try:
        element = driver.find_element(AppiumBy.ACCESSIBILITY_ID, accessibility_id)
        element.click()
        time.sleep(1)
        return {"status": "success", "report": f"Clicked element with accessibility ID: {accessibility_id}"}
    except Exception as e:
        return {"status": "error", "report": f"Failed to click element: {e}"}


def click_element_by_name(driver: webdriver.Remote, name: str) -> Dict[str, str]:
    """
    Click an element by its name/label.
    """
    from appium.webdriver.common.appiumby import AppiumBy
    try:
        element = driver.find_element(AppiumBy.NAME, name)
        element.click()
        time.sleep(1)
        return {"status": "success", "report": f"Clicked element with name: {name}"}
    except Exception as e:
        return {"status": "error", "report": f"Failed to click element: {e}"}


def swipe(driver: webdriver.Remote, direction: str) -> Dict[str, str]:
    """
    Swipe in a direction.

    Args:
        driver: Appium driver
        direction: 'up', 'down', 'left', or 'right'
    """
    try:
        driver.execute_script('mobile: swipe', {'direction': direction})
        time.sleep(0.5)
        return {"status": "success", "report": f"Swiped {direction}."}
    except Exception as e:
        return {"status": "error", "report": f"Swipe failed: {e}"}


def tap_coordinates(driver: webdriver.Remote, x: int, y: int) -> Dict[str, str]:
    """
    Tap at specific coordinates.
    """
    try:
        driver.execute_script('mobile: tap', {'x': x, 'y': y})
        time.sleep(0.5)
        return {"status": "success", "report": f"Tapped at ({x}, {y})."}
    except Exception as e:
        return {"status": "error", "report": f"Tap failed: {e}"}
