3DP PART PICKER | COM-CONSTRUCT | v0.1.5
Experimental Linux / Wine installer

IMPORTANT: Autodesk Fusion is not a native Linux desktop application. This
package is ONLY for a working Windows Fusion installation inside Wine or Bottles.
It does not install Fusion, Wine, Bottles, Autodesk licenses, or graphics drivers.
The package is unsigned and has not been tested in a live Wine Fusion session.
Users running Fusion in a Windows virtual machine should use the Windows EXE.

INSTALL
1. Extract the complete ZIP (keep the ThreeDPPartPicker folder next to the script).
2. Save your designs and quit Fusion completely.
3. Open a Terminal in the extracted folder. Run:

   python3 install-3dpp-linux.py

4. Choose the detected Wine Fusion AddIns folder if multiple are found.
5. Confirm the destination and installation. No sudo or admin access is needed.
6. Open your existing Fusion installation in the same Wine prefix. Look for the
   green 3DPP icon in the Design/SOLID Insert panel. If necessary, start 3DPP from
   Fusion's Utilities > Scripts and Add-Ins dialog.

CUSTOM LOCATIONS
The installer looks in $WINEPREFIX, ~/.wine, and typical Bottles/Flatpak Bottles
locations. For another prefix (such as Lutris or a custom Wine installation):

   python3 install-3dpp-linux.py --wine-prefix "/path/to/wine-prefix"

Or give the full existing Fusion AddIns folder:

   python3 install-3dpp-linux.py --addins-dir "/path/to/prefix/drive_c/users/USER/AppData/Roaming/Autodesk/Autodesk Fusion 360/API/AddIns"

Use --list to inspect discovered destinations without changing anything.
Both Autodesk Fusion and Autodesk Fusion 360 folder names are recognized.
Symlinked installation paths are refused; for an unusual configuration, use
Fusion's documented manual add-in installation process in the Wine environment.

UPGRADES AND BACKUPS
The installer only changes ThreeDPPartPicker. A previous 3DPP installation is
backed up under the adjacent API/3DPP-Backups directory. It leaves the original
Voron Construct plugin, configuration and database untouched.

Data and verified masses still update from COM-Toolheads and COM-Construct via
Refresh library. v0.1.5 registers only the launcher at Fusion startup; clicking
the green icon loads the catalog and release checker. Close unloads the picker.
The updater inside Wine may identify the Windows Fusion runtime as Windows and
offer the Windows EXE, not this wrapper. For future Linux package updates, use the
matching Linux release ZIP and run its installer again in the same prefix. If a
new Linux package is not available, follow the manual installation instructions
in the standard add-in ZIP. No silent installation or forced restart occurs.

TROUBLESHOOTING
Fusion and its embedded browser must already work under Wine. The installer
cannot fix unsupported Wine graphics/UI/API behavior, or enable desktop plugins
in the browser-based Fusion service. If the palette or insertion does not work,
report the Wine version, distribution, Fusion version, and error message to TVM.

CREDITS
TheVoronModder (TVM), HARTK / PrintersForAnts, Maple Leaf Makers, all
VoronConstruct360 contributors and the open-source 3D printing community.
