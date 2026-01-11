"""
iOS UI Elements Extractor
Extracts UI hierarchy from iOS devices using Appium page_source.
"""

import xml.etree.ElementTree as ET
from typing import Set, List, Dict, Any
from appium import webdriver


def extract_ios_attributes(xml_string: str) -> tuple:
    """
    Parse iOS page source XML and extract unique attributes.

    Args:
        xml_string: XML string from driver.page_source

    Returns:
        Tuple of (types, accessibility_ids, names, labels, actionable_elements)
    """
    root = ET.fromstring(xml_string)

    types: Set[str] = set()
    accessibility_ids: Set[str] = set()
    names: Set[str] = set()
    labels: Set[str] = set()
    actionable_elements: List[Dict[str, Any]] = []

    for elem in root.iter():
        # Get element type (XCUIElementType...)
        elem_type = elem.attrib.get("type", elem.tag)
        if elem_type:
            types.add(elem_type)

        # Get accessibility identifier
        acc_id = elem.attrib.get("name", "")
        if acc_id:
            accessibility_ids.add(acc_id)

        # Get label (visible text)
        label = elem.attrib.get("label", "")
        if label:
            labels.add(label)

        # Get value
        value = elem.attrib.get("value", "")
        if value:
            names.add(value)

        # Check if element is actionable (enabled and visible)
        enabled = elem.attrib.get("enabled", "false") == "true"
        visible = elem.attrib.get("visible", "false") == "true"
        accessible = elem.attrib.get("accessible", "false") == "true"

        if enabled and visible:
            actionable_elements.append({
                "type": elem_type,
                "name": acc_id,
                "label": label,
                "value": value,
                "accessible": accessible,
                "x": elem.attrib.get("x", ""),
                "y": elem.attrib.get("y", ""),
                "width": elem.attrib.get("width", ""),
                "height": elem.attrib.get("height", "")
            })

    return types, accessibility_ids, names, labels, actionable_elements


def ui_elements(driver: webdriver.Remote) -> str:
    """
    Get UI elements dump from iOS device via Appium driver.

    Args:
        driver: Appium WebDriver instance

    Returns:
        Formatted string containing UI element information
    """
    print("[*] Dumping iOS UI hierarchy...")

    try:
        xml_source = driver.page_source
    except Exception as e:
        return f"Error getting page source: {e}"

    # Save XML for debugging
    xml_file = "ios_ui_dump.xml"
    with open(xml_file, "w", encoding="utf-8") as f:
        f.write(xml_source)
    print(f"[*] XML saved as {xml_file}")

    types, accessibility_ids, names, labels, actionable_elements = extract_ios_attributes(xml_source)

    full_output = ""

    full_output += "\n=== ELEMENT TYPES ===" + "\n"
    for t in sorted(types):
        full_output += t + "\n"

    full_output += "\n=== ACCESSIBILITY IDS (name attribute) ===" + "\n"
    for a in sorted(accessibility_ids):
        if a.strip():
            full_output += a + "\n"

    full_output += "\n=== LABELS (visible text) ===" + "\n"
    for l in sorted(labels):
        if l.strip():
            full_output += l + "\n"

    full_output += "\n=== VALUES ===" + "\n"
    for n in sorted(names):
        if n.strip():
            full_output += n + "\n"

    full_output += "\n=== ACTIONABLE ELEMENTS (enabled & visible) ===" + "\n"
    for elem in actionable_elements:
        if elem.get("label") or elem.get("name"):
            full_output += str(elem) + "\n"

    return full_output


def ui_elements_from_xml(xml_file: str) -> str:
    """
    Parse UI elements from a saved XML file.

    Args:
        xml_file: Path to XML file

    Returns:
        Formatted string containing UI element information
    """
    with open(xml_file, "r", encoding="utf-8") as f:
        xml_source = f.read()

    types, accessibility_ids, names, labels, actionable_elements = extract_ios_attributes(xml_source)

    full_output = ""

    full_output += "\n=== ELEMENT TYPES ===" + "\n"
    for t in sorted(types):
        full_output += t + "\n"

    full_output += "\n=== ACCESSIBILITY IDS ===" + "\n"
    for a in sorted(accessibility_ids):
        if a.strip():
            full_output += a + "\n"

    full_output += "\n=== LABELS ===" + "\n"
    for l in sorted(labels):
        if l.strip():
            full_output += l + "\n"

    full_output += "\n=== ACTIONABLE ELEMENTS ===" + "\n"
    for elem in actionable_elements:
        if elem.get("label") or elem.get("name"):
            full_output += str(elem) + "\n"

    return full_output


if __name__ == "__main__":
    # Test with a saved XML file
    import sys
    if len(sys.argv) > 1:
        result = ui_elements_from_xml(sys.argv[1])
        print(result)
    else:
        print("Usage: python get_ui_elements.py <xml_file>")
        print("Or use ui_elements(driver) with an Appium driver instance.")
