"""COM Toolheads 3dp Part Picker — independent Fusion add-in.

Original implementation. It never imports, changes, or replaces VoronConstruct360.
Uses Autodesk's public Fusion API and public COM repositories only.
"""
import json
import traceback
from pathlib import Path

import adsk.core
import adsk.fusion

ROOT = Path(__file__).resolve().parent
CMD_ID = 'TheVoronModder_3DPP_OpenPicker_v1'
PALETTE_ID = 'TheVoronModder_3DPP_Palette_v1'
PANEL_IDS = ('InsertPanel', 'SolidInsertPanel')
_app = None
_ui = None
_catalog = None
_updater = None
_handlers = []
_palette_handlers = []
_command_handlers = []
_panels = []
_build_draft = []
_unloading = False


def _error(title):
    if _ui:
        _ui.messageBox(title + '\n\n' + traceback.format_exc())


def _find_panels():
    workspace = _ui.workspaces.itemById('FusionSolidEnvironment')
    for identifier in PANEL_IDS:
        panel = workspace.toolbarPanels.itemById(identifier) if workspace else None
        if not panel:
            panel = _ui.allToolbarPanels.itemById(identifier)
        if panel:
            return [panel]
    panel = _ui.allToolbarPanels.itemById('SolidScriptsAddinsPanel')
    return [panel] if panel else []


def _mass_g(component):
    try:
        return component.getPhysicalProperties(adsk.fusion.CalculationAccuracy.MediumCalculationAccuracy).mass * 1000.0
    except Exception:
        try:
            return component.physicalProperties.mass * 1000.0
        except Exception:
            return None


def _insert(identifier):
    import tempfile
    # Called from a palette HTMLEvent, not a Command execute/preview event.
    design = adsk.fusion.Design.cast(_app.activeProduct)
    if not design:
        raise RuntimeError('Open a Fusion Design document before inserting a component.')
    part = _catalog.find(identifier)
    if not part or not part['available']:
        raise ValueError('No published Fusion archive is linked to this part.')
    if not part['model'].lower().endswith('.f3d'):
        raise ValueError('Fusion assembly archives (.f3z) must be uploaded through the Fusion Data Panel. Use Open archive instead.')
    root = design.rootComponent
    before = _mass_g(root)
    with tempfile.TemporaryDirectory(prefix='3DPP-') as folder:
        part, file = _catalog.download_f3d(identifier, folder)
        manager = _app.importManager
        options = manager.createFusionArchiveImportOptions(str(file))
        if not options:
            raise RuntimeError('Fusion could not create native archive import options.')
        if not manager.importToTarget(options, root):
            raise RuntimeError('Fusion did not report a successful import. Inspect your design before retrying.')
    after = _mass_g(root)
    measured = part['grams'] if part['evidence'] == 'measured' else None
    # Root mass delta gives an approximate inserted mass, not a guarantee of COM.
    delta = None if before is None or after is None else round(after - before, 4)
    if delta is not None and delta < 0:
        delta = None
    message = 'Imported ' + part['name'] + ' as a native Fusion archive into the active design.'
    if measured is not None:
        message += ' Reference measured mass: {:.2f} g.'.format(measured)
    if delta is not None:
        message += ' Fusion mass increase: {:.2f} g.'.format(delta)
        if measured is not None and abs(delta - measured) > max(0.05, measured * 0.01):
            message += ' Difference detected; check physical materials and mass properties.'
    else:
        message += ' Check the imported component’s physical properties in Fusion.'
    return {'ok': True, 'message': message, 'massDelta': delta, 'referenceMass': measured}


class _PaletteMessage(adsk.core.HTMLEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args):
        try:
            event = adsk.core.HTMLEventArgs.cast(args)
            if event.action == 'response':
                return
            if _catalog is None or _updater is None:
                raise RuntimeError('3DPP is unloaded. Open it with the green toolbar icon.')
            data = json.loads(event.data or '{}')
            if event.action == 'catalog':
                return_value = _catalog.payload()
                return_value['buildDraft'] = list(_build_draft)
            elif event.action == 'saveBuild':
                items = data.get('items', [])
                if not isinstance(items, list) or len(items) > 10000:
                    raise ValueError('Invalid build list.')
                draft = {}
                for item in items:
                    if isinstance(item, list) and len(item) == 2 and isinstance(item[0], str) and 0 < len(item[0]) <= 256 and type(item[1]) is int and 1 <= item[1] <= 9999:
                        draft[item[0]] = item[1]
                _build_draft[:] = [list(item) for item in draft.items()]
                return_value = {'ok': True}
            elif event.action == 'refresh':
                return_value = _catalog.refresh()
            elif event.action == 'updateStatus':
                return_value = _updater.snapshot()
            elif event.action == 'checkUpdates':
                return_value = _updater.start()
            elif event.action == 'downloadUpdate':
                return_value = _updater.open('download')
            elif event.action == 'releaseNotes':
                return_value = _updater.open('notes')
            elif event.action == 'insert':
                return_value = _insert(str(data.get('id', '')))
            elif event.action == 'dock':
                palette = _ui.palettes.itemById(PALETTE_ID)
                if not palette:
                    raise RuntimeError('3DPP palette is not available.')
                mode = data.get('mode')
                if mode not in ('right', 'float'):
                    raise ValueError('Unknown palette position.')
                _set_docking(palette, mode)
                return_value = {'ok': True, 'message': 'Right-side docking requested.' if mode == 'right' else 'Floating palette requested.'}
            elif event.action == 'archive':
                import webbrowser
                from .catalog import browser_url
                part = _catalog.find(str(data.get('id', '')))
                if not part or not part['available']:
                    raise ValueError('No published archive found.')
                webbrowser.open(browser_url(part['model']))
                return_value = {'ok': True, 'message': 'Opened native archive on GitHub.'}
            elif event.action == 'openLink':
                import webbrowser
                from .catalog import GITHUB
                links = {'repository': GITHUB, 'picker': 'https://thevoronmodder.github.io/COM-Toolheads/weights.html',
                         'voron': 'https://github.com/MapleLeafMakers/VoronConstruct360',
                         'hartk': 'https://github.com/PrintersForAnts/Voron-Construct',
                         'contributors': 'https://github.com/MapleLeafMakers/VoronConstruct360/graphs/contributors'}
                if data.get('key') not in links:
                    raise ValueError('Unknown link.')
                webbrowser.open(links[data['key']])
                return_value = {'ok': True}
            else:
                raise ValueError('Unknown 3DPP request.')
            event.returnData = json.dumps(return_value, ensure_ascii=False)
        except Exception as err:
            try:
                event.returnData = json.dumps({'ok': False, 'message': str(err)}, ensure_ascii=False)
            except Exception:
                _error('3DPP palette request failed.')


def _set_docking(palette, mode):
    # Set the docking permission explicitly and set its position only once the
    # palette is visible. A hidden palette can ignore an initial docking request.
    palette.dockingOption = adsk.core.PaletteDockingOptions.PaletteDockOptionsToVerticalOnly
    palette.dockingState = (adsk.core.PaletteDockingStates.PaletteDockStateRight
                            if mode == 'right' else adsk.core.PaletteDockingStates.PaletteDockStateFloating)


class _PaletteClosed(adsk.core.UserInterfaceGeneralEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args):
        # Native Close normally only hides a palette. Dispose of ours instead.
        _unload_picker()


def _unload_picker():
    global _catalog, _updater, _unloading
    if _unloading:
        return
    _unloading = True
    try:
        if _updater is not None:
            _updater.close()
        _updater = None
        _catalog = None
        palette = _ui.palettes.itemById(PALETTE_ID) if _ui else None
        if palette:
            # Stop JavaScript polling even if Fusion refuses immediate deletion.
            try:
                palette.sendInfoToHTML('3dppShutdown', '{}')
            except Exception:
                pass
            try:
                palette.isVisible = False
                palette.deleteMe()
            except Exception:
                pass
        # Retain handler references only if Fusion still owns a hidden palette.
        if not _ui or not _ui.palettes.itemById(PALETTE_ID):
            _palette_handlers.clear()
    finally:
        _unloading = False


def _show_palette():
    global _catalog, _updater
    # Defer all catalog and network modules until the toolbar command is clicked.
    # Fusion starts with only the small command definition and icon registered.
    from .catalog import Catalog
    from .updates import UpdateChecker

    palette = _ui.palettes.itemById(PALETTE_ID)
    if palette and _catalog is None:
        _unload_picker()
        palette = _ui.palettes.itemById(PALETTE_ID)
        if palette:
            raise RuntimeError('Fusion could not dispose of the previous picker. Restart Fusion and try again.')
    first_open = not palette
    if not palette:
        _catalog = Catalog()
        _updater = UpdateChecker()
        url = (ROOT / 'palette.html').as_uri()
        # Explicitly select Fusion's Qt browser. This uses the established palette
        # API and leaves asynchronous JS bridge initialization to the frontend.
        try:
            palette = _ui.palettes.add(PALETTE_ID, '3dp Part Picker | COM-Construct', url, False, True, True, 530, 720, True)
        except (AttributeError, TypeError):
            palette = _ui.palettes.add2(PALETTE_ID, '3dp Part Picker | COM-Construct', url, False, True, True, 530, 720)
        if not palette:
            raise RuntimeError('Unable to create the 3DPP palette.')
        handler = _PaletteMessage()
        palette.incomingFromHTML.add(handler)
        closed = _PaletteClosed()
        palette.closed.add(closed)
        _palette_handlers.extend((handler, closed))
    palette.isVisible = True
    if first_open:
        # Docking is a convenience; never prevent the connected picker opening
        # if the host refuses docking (e.g. another palette owns the edge).
        try:
            _set_docking(palette, 'right')
        except Exception:
            pass
        _updater.start()
    # A best-effort notification also gives an already-rendered palette a way to
    # initiate its handshake. It is fine if the page is still loading.
    try:
        palette.sendInfoToHTML('3dppBridgeReady', '{}')
    except Exception:
        pass


class _ShowCommand(adsk.core.CommandEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args):
        try:
            _show_palette()
        except Exception:
            _unload_picker()
            _error('Unable to open 3dp Part Picker.')


class _CommandDestroyed(adsk.core.CommandEventHandler):
    def __init__(self, execute_handler):
        super().__init__()
        self.execute_handler = execute_handler

    def notify(self, args):
        for handler in (self.execute_handler, self):
            if handler in _command_handlers:
                _command_handlers.remove(handler)


class _Created(adsk.core.CommandCreatedEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args):
        handler = _ShowCommand()
        args.command.execute.add(handler)
        destroyed = _CommandDestroyed(handler)
        args.command.destroy.add(destroyed)
        _command_handlers.extend((handler, destroyed))


def run(context):
    global _app, _ui, _panels
    try:
        _app = adsk.core.Application.get()
        _ui = _app.userInterface
        definition = _ui.commandDefinitions.itemById(CMD_ID)
        if not definition:
            definition = _ui.commandDefinitions.addButtonDefinition(CMD_ID, '3dp Part Picker',
                'Search COM-Construct native Fusion components and physically measured reference masses.', str(ROOT / 'resources'))
        handler = _Created()
        definition.commandCreated.add(handler)
        _handlers.append(handler)
        _panels = _find_panels()
        if not _panels:
            raise RuntimeError('Fusion Insert panel was not found.')
        for panel in _panels:
            control = panel.controls.itemById(CMD_ID)
            if not control:
                control = panel.controls.addCommand(definition)
            control.isPromotedByDefault = True
            control.isPromoted = True
        # No palette, CSV parsing, catalog import, or network work on startup.
    except Exception:
        _error('3dp Part Picker could not start.')


def stop(context):
    try:
        if not _ui:
            return
        _unload_picker()
        for panel in _panels:
            control = panel.controls.itemById(CMD_ID)
            if control:
                control.deleteMe()
        definition = _ui.commandDefinitions.itemById(CMD_ID)
        if definition:
            definition.deleteMe()
        _handlers.clear()
        _command_handlers.clear()
        _build_draft.clear()
        _panels.clear()
    except Exception:
        _error('Unable to stop 3dp Part Picker.')
