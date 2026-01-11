# iOS Automated Testing

AI-powered iOS application testing framework using Appium, WebDriverAgent, and LLM integration.

## Features

- Automated iOS device testing via Appium/XCUITest
- AI-powered test generation and execution using LLMs (Google Gemini, OpenAI GPT-4, Claude)
- Streamlit-based dashboard for easy test management
- Support for both manual testing and batch test execution from Excel files
- Exploratory testing capabilities
- Screenshot capture and result logging

## Prerequisites

- macOS with Xcode installed
- iOS device or simulator
- Node.js (for Appium)
- Python 3.10+
- Apple Developer account (for physical device testing)

## Installation

### 1. Install Appium

```bash
npm install -g appium
appium driver install xcuitest
```

### 2. Install Python dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Install additional tools

```bash
# Install tidevice for iOS device management
pip install tidevice

# Install libimobiledevice (optional, for device info)
brew install libimobiledevice
```

### 4. WebDriverAgent Setup (Physical Devices)

For physical iOS devices, you need to build and sign WebDriverAgent:

```bash
# Navigate to WDA project
cd ~/.appium/node_modules/appium-xcuitest-driver/node_modules/appium-webdriveragent

# Open in Xcode
open WebDriverAgent.xcodeproj
```

In Xcode:
1. Select `WebDriverAgentRunner` target
2. Go to Signing & Capabilities
3. Enable "Automatically manage signing"
4. Select your Apple Developer Team
5. Build to your device (Cmd+R)

Alternatively, build from command line:

```bash
xcodebuild -project ~/.appium/node_modules/appium-xcuitest-driver/node_modules/appium-webdriveragent/WebDriverAgent.xcodeproj \
  -scheme WebDriverAgentRunner \
  -destination "id=YOUR_DEVICE_UDID" \
  -allowProvisioningUpdates \
  DEVELOPMENT_TEAM="YOUR_TEAM_ID" \
  build-for-testing
```

### 5. Trust WebDriverAgent on Device

After installing WDA on a physical device:
1. Go to Settings > General > VPN & Device Management
2. Trust your developer certificate

## Configuration

### Driver Configuration

The Appium driver is configured in `core/ios_device.py`. Key capabilities:

```python
options.set_capability("wdaLaunchTimeout", 240000)
options.set_capability("wdaConnectionTimeout", 240000)
options.set_capability("derivedDataPath", "/path/to/DerivedData/WebDriverAgent-xxx")
options.set_capability("xcodeOrgId", "YOUR_TEAM_ID")
options.set_capability("xcodeSigningId", "Apple Development")
```

Update these values with your signing credentials.

## Usage

### 1. Start Appium Server

```bash
appium --relaxed-security
```

### 2. Run the Dashboard

```bash
source venv/bin/activate
streamlit run app.py
```

### 3. Access the Dashboard

Open http://localhost:8501 in your browser.

### 4. Configure and Run Tests

1. Select your connected iOS device
2. Enter the Bundle ID of the app to test
3. Choose test mode:
   - **Manual Testing**: Enter a test requirement/scenario
   - **Upload Test Suite**: Upload an Excel file with test cases
4. Configure LLM settings (API key, model)
5. Click "Start Test"

## Project Structure

```
ios_automated_testing/
├── app.py                 # Streamlit dashboard
├── core/
│   ├── ios_device.py      # Device management & Appium driver
│   └── orchestrator.py    # Test orchestration
├── agents/                # AI agent modules
├── tools/                 # Generated tool registry
├── screenshots/           # Test screenshots
├── requirements.txt       # Python dependencies
└── Results.xlsx           # Test results output
```

## Troubleshooting

### WebDriverAgent Connection Issues

**Error: `ECONNREFUSED 127.0.0.1:8100`**

WDA is not running. Solutions:
1. Ensure device is unlocked
2. Kill stale processes: `pkill iproxy`
3. Rebuild WDA in Xcode

**Error: `ECONNRESET`**

WDA session crashed. Solutions:
1. Check if WDA app is trusted on device
2. Restart Appium server
3. Ensure device screen is on during test

### Port Conflicts

If port 8100 is in use:
```bash
lsof -i :8100
kill <PID>
```

### Signing Issues

Ensure your `xcodeOrgId` matches your Apple Developer Team ID:
```bash
security find-identity -v -p codesigning
```

## License

MIT License

## Contributing

Pull requests are welcome. For major changes, please open an issue first.
