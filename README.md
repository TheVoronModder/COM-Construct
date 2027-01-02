# COM-Construct

**Engineered around the mass. Built for the community.**

COM-Construct is a native Fusion CAD library built to help 3D printing enthusiasts, makers and engineers design better-balanced toolheads and motion systems using physically measured hardware masses and accessible, reusable component models.

[![Open 3DP Part Picker](https://img.shields.io/badge/3DP_Part_Picker-Launch_Web_App-208C58?style=for-the-badge)](https://thevoronmodder.github.io/COM-Toolheads/weights.html)
[![Download Fusion Add-in](https://img.shields.io/badge/3DPP-Download_Fusion_Add--in-146B47?style=for-the-badge)](#install-3dp-part-picker)
[![COM Toolheads](https://img.shields.io/badge/COM_Toolheads-Project_Website-34493E?style=for-the-badge)](https://thevoronmodder.github.io/COM-Toolheads/)

## ![3DP Part Picker logo](Installation%20v0.1.5/Linux/3DPP-Linux-Wine-Setup-v0.1.5/ThreeDPPartPicker/resources/32x32.png) 3DP Part Picker

**Find the part. Know its mass. Build smarter.**

3DP Part Picker (3DPP) brings the COM-Construct hardware library directly into Autodesk Fusion and provides a matching web-based part picker for anyone planning a build.

### What you can do

- Search hardware, extruder components, motors, bearings, fans, electronics, hotends and other components by name or category.
- View recorded, scale-verified component weights and contributor information where available.
- Add parts to a build list, adjust quantities and calculate the combined reference mass.
- Insert available native `.f3d` Fusion archives directly into the active CAD design.
- Refresh the library from GitHub as new CAD models and verified measurements are published.
- Dock the Fusion picker on the right or float it, and open it when needed without loading the full catalog at Fusion startup. (Also use it on a second screen!)

The 3DPP Fusion add-in is independent of VoronConstruct360. Both can be installed together. Refreshing the public library does not require a personal GitHub API token.

**[Open the web-based 3DP Part Picker](https://thevoronmodder.github.io/COM-Toolheads/weights.html)** — no Fusion installation required to browse or build a weight list.

## Install 3DP Part Picker

![Fusion add-in](https://img.shields.io/badge/Fusion_Add--in-v0.1.5-208C58?style=flat-square)

The installation packages are maintained in this repository. Choose the download for your platform:

| Platform | Download | Notes |
| --- | --- | --- |
| Windows | [Windows installer (.exe)](Installation%20v0.1.5/Windows/3DPP-Setup-v0.1.5.exe) · [Manual ZIP](Installation%20v0.1.5/Windows/3DPP-Fusion-Addin-v0.1.5.zip) | Official Fusion for Windows; save your work and close Fusion before installing. |
| macOS | [Mac installer ZIP](Installation%20v0.1.5/MAC/3DPP-Fusion-Addin-v0.1.5%20%28MAC%29.zip) | Extract and follow the included setup instructions. Unsigned preview; live macOS testing is still needed. |
| Linux (Wine/Bottles) | [Experimental Linux installer ZIP](Installation%20v0.1.5/Linux/3DPP-Linux-Wine-Setup-v0.1.5.zip) | Requires an existing working Windows Fusion installation under Wine/Bottles. Not native Linux support; live testing is still needed. |

[Browse all installation files](Installation%20v0.1.5/) · [Detailed setup and usage instructions](Installation%20v0.1.5/Linux/3DPP-Linux-Wine-Setup-v0.1.5/ThreeDPPartPicker/README.md) · [Linux installation guide](Installation%20v0.1.5/Linux/3DPP-Linux-Wine-Setup-v0.1.5/README-LINUX.txt)

After installing, open Fusion and click the green **3DPP** icon in the **Design → Solid → Insert** toolbar. If necessary, enable the add-in under **Utilities → Scripts and Add-Ins**. Open the picker, wait for the Fusion bridge to connect, and search for your first part.

## COM Calculated Hardware

[**Browse the native Fusion hardware library**](COM%20Calculated%20Hardware/)

The goal is simple: provide CAD components with mass properties that are as useful as possible for real-world toolhead and motion-system design. Each recorded reference weight represents a physical measurement where designated as verified. Native Fusion files are used so their material and mass-property information can be retained through the intended CAD workflow.

The catalog is continuously growing. The [master weights database](https://github.com/TheVoronModder/COM-Toolheads/blob/main/weights.csv) records reference masses, model links, categories, brands, contributors and verification methods where available. Always check actual imported CAD mass against the recorded reference mass, especially when performing a center-of-mass study.

## Density & Mass Calculator

Use this utility to calculate the effective material density required to match a real, measured component mass without changing its CAD geometry.

$$
\rho_{new} = \rho_{current} \times \frac{m_{target}}{m_{current}}
$$

[![Launch Calculator](https://img.shields.io/badge/Launch-Density_%26_Mass_Calculator-00875A?style=for-the-badge&logo=calculator&logoColor=white)](https://thevoronmodder.github.io/SB-COM/)

Matching total mass through uniform density does not reproduce the true internal mass distribution or guarantee an accurate center of mass. The part-picker build-list total is a reference mass, not a full COM calculation. Independently verify geometry, mass and suitability for your application.

## Contribute to the library

Help us build a more useful reference for the entire community. If you have a part to contribute, please include:

- Manufacturer, part name, part number or relevant revision.
- Physically measured mass in grams and the verification method (for example, a scale).
- Contributor name or handle for attribution.
- Native Fusion archive (`.f3d`) where available, with permission to share it and any applicable original license notices.

[Report an issue or propose an addition](https://github.com/TheVoronModder/COM-Construct/issues). Please don't publish private or proprietary third-party CAD without permission.

## Community first. Commercial partnerships welcome.

COM-Construct and 3DPP are built for the makers, students, educators and enthusiasts who drive the 3D printing community forward.

See our [Community First License notice](LICENSE/LICENSE.md) and [historical MIT license](LICENSE/LICENSE-MIT-LEGACY.txt) for the permissions and scope applicable to covered material. Previously granted MIT, GPL and other applicable rights remain unaffected. Future rights-cleared materials are subject to their identified release-specific terms and scope.

**Businesses, manufacturers and software developers:** interested in official commercial integrations or licensing? We welcome collaboration. Contact TheVoronModder at **[thevoronmodder@gmail.com](mailto:thevoronmodder@gmail.com)** to discuss your project.

## Community acknowledgments

This workflow would not be possible without the people who helped make component libraries and accessible CAD resources a reality:

- [HARTK / PrintersForAnts — Voron-Construct](https://github.com/PrintersForAnts/Voron-Construct) for pioneering the component-library workflow.
- [Maple Leaf Makers — VoronConstruct360](https://github.com/MapleLeafMakers/VoronConstruct360) and [all its contributors](https://github.com/MapleLeafMakers/VoronConstruct360/graphs/contributors) for their work on native Fusion library access.
- The hardware manufacturers, community contributors and the wider 3D printing community who share models, measurements, ideas and testing.

3DPP is an independent implementation. These projects remain separate and are governed by their own licenses.

---

**TheVoronModder (TVM)** · [COM Toolheads](https://thevoronmodder.github.io/COM-Toolheads/) · [GitHub](https://github.com/TheVoronModder)
