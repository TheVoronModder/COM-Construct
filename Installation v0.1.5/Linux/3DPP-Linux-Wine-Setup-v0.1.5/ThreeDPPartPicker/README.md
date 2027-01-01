# 3dp Part Picker (3DPP) — COM-Construct for Fusion

**Independent add-in, v0.1.5 preview.** The green 3DPP button is a separate command from the red Voron Construct button. Installing or stopping 3DPP does not alter the original Construct add-in or its files, repository selection, credentials, or database.

## Install

Close Fusion. On Windows, the self-contained `3DPP-Setup.exe` installs the included add-in into your user AddIns folder. On macOS, extract the versioned `3DPP-Fusion-Addin-v0.1.5.zip` and double-click `Install 3DPP.command` beside the add-in folder; confirm the location in Terminal. The unsigned setup uses only macOS built-in tools and does not require administrator access. For manual installation on either platform, extract the `ThreeDPPartPicker` folder from `3DPP-Fusion-Addin.zip` into the Fusion AddIns directory, or use Fusion's Scripts and Add-Ins dialog to add an add-in from your device.

- Windows: `%appdata%\Autodesk\Autodesk Fusion 360\API\AddIns`
- macOS: `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns`

The Mac installer also detects the alternate Autodesk Fusion/API/AddIns folder and backs up existing 3DPP versions. If macOS blocks the unsigned command, use the documented manual installation instead; do not disable system security. The same Python add-in is packaged for Intel and Apple Silicon Fusion installations, but this Mac setup requires live testing on macOS.

Start Fusion. Under Utilities → Scripts and Add-Ins, select `ThreeDPPartPicker` and Run if it is not already running. Find the green 3DPP icon in the Design/SOLID Insert panel. Fusion may put the command inside the Insert dropdown if the toolbar is collapsed.

## Use

Only the green toolbar button is registered on Fusion startup; the picker, CSV catalog and GitHub updater load on demand. Click the native **Close** button to unload the palette and catalog. The selected part IDs and quantities are retained for the current Fusion session; reopen and refresh to resolve any saved items missing from the bundled snapshot. No background polling while closed. An update request already in flight may finish without updating the closed picker.

Wait for **Fusion bridge: Connected** at the top of the palette. If the webview initializes slowly, it retries automatically; **Connect Fusion** is available for manual reconnection. Once connected, Insert CAD is enabled.

- 3DPP opens docked on the right by default. Use **Dock right** or **Float** to change placement at any time; you can also drag the native palette title bar. Your selected parts remain in the palette when its placement changes.
- Search the included snapshot of the COM-Construct native CAD library and the physically measured component-mass CSV from COM-Toolheads.
- Select **Refresh library** for current published data. This uses the public repositories without needing a GitHub PAT. GitHub's unauthenticated API is rate-limited; the add-in retains its available catalog if a refresh fails.
- **Insert CAD** downloads an available `.f3d` archive and imports it into the active design's root component using Fusion's native archive import API. Inspect and position the imported component in Fusion. `.f3z` files must instead be uploaded through Fusion's Data Panel; use Open archive.
- Select known measured/reference parts and quantities for a running build mass. This list does not automatically track every component in your Fusion design.
- Compare native Fusion mass properties with the measured reference. Uniform effective density can match total mass, but does not guarantee a correct center of mass or inertia. Missing measurements, ambiguous filenames, or unpublished model links remain clearly marked.

The original Voron Construct add-in is optional and separate. Keep it installed to use the Voron library or other repositories. If you previously configured it to use COM-Construct, set its repository field to `PrintersForAnts/Voron-Construct` to use the original Voron library instead.

## Plugin updates

3DPP automatically checks the public COM-Toolheads GitHub Releases once when you first open the picker (and each time you reopen it) in a background worker. The result appears in the palette when opened. **Check for updates** retries manually. When a newer compatible published release exists, click **Download vX.Y.Z** to open the official release asset in your browser. Save your designs, close Fusion, then run the downloaded Windows installer (or extract the ZIP and run Install 3DPP.command on macOS). No silent downloads, execution, overwrite or restart. If GitHub is offline or rate-limited, the installed plugin keeps working. This is separate from **Refresh library**, which reads weights and CAD paths.

### Maintainer: publish an update

1. Increment the add-in manifest package version (three numbers, e.g. `0.1.6`), update its displayed version, and build/test the installer and manual ZIP.
2. On https://github.com/TheVoronModder/COM-Toolheads/releases/new, make a GitHub Release with tag `3dpp-v0.1.6` (replace version with the actual build), title `3DPP v0.1.6`, and release notes. Do not mark it as pre-release or leave it as a draft when ready for stable users.
3. Attach the versioned Windows `3DPP-Setup-v0.1.6.exe` and macOS/manual `3DPP-Fusion-Addin-v0.1.6.zip` assets before publishing. Names must exactly match the release version. Include SHA-256 checksums in the release notes; distribute only trusted builds.
4. Publish. Existing update-enabled installations detect a newer compatible version the next time 3DPP is opened or on a manual update check. Uploading CAD files or editing weights.csv does not require a plugin release.

## Credit

Original 3DPP code, icon, measurements, and COM-Construct integration: TheVoronModder.

This component library workflow would not be possible without the incredible work of:

- [HARTK / PrintersForAnts — Voron-Construct](https://github.com/PrintersForAnts/Voron-Construct)
- [Maple Leaf Makers — VoronConstruct360](https://github.com/MapleLeafMakers/VoronConstruct360)
- [All VoronConstruct360 contributors](https://github.com/MapleLeafMakers/VoronConstruct360/graphs/contributors)
- The wider open-source 3D printing community who model, test and maintain hardware libraries.

3DPP is an independent implementation using Autodesk's documented Fusion API. It does not redistribute VoronConstruct360's source code or modify that add-in.

