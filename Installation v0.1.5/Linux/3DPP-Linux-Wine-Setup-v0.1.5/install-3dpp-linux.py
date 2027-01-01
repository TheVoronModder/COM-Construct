#!/usr/bin/env python3
"""Experimental installer for 3DPP v0.1.5 in an existing Wine Fusion prefix."""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

VERSION = '0.1.5'
ADDIN = 'ThreeDPPartPicker'
PRODUCTS = ('Autodesk Fusion 360', 'Autodesk Fusion')
REQUIRED = ('ThreeDPPartPicker.py', 'ThreeDPPartPicker.manifest', 'catalog.py', 'updates.py',
            'palette.html', 'palette.js', 'resources/32x32.png', 'data/weights.csv')


def absolute(path):
    return Path(os.path.abspath(os.path.expanduser(str(path))))


def no_links(path):
    for item in (path, *path.parents):
        if item.is_symlink():
            raise ValueError('Symbolic link in installation path: {}'.format(item))


def validate_target(path):
    target = absolute(path)
    tail = tuple(part.casefold() for part in target.parts[-4:])
    allowed = [('autodesk', product.casefold(), 'api', 'addins') for product in PRODUCTS]
    if tail not in allowed or not target.parent.parent.is_dir():
        raise ValueError('Choose a Fusion user API/AddIns directory in an existing Wine installation.')
    no_links(target)
    if target.exists() and not target.is_dir():
        raise ValueError('The AddIns path is occupied by a file.')
    return target


def check_payload(payload):
    if not payload.is_dir() or payload.is_symlink():
        raise ValueError('Extract the entire ZIP; the ThreeDPPartPicker folder must be beside this script.')
    if any(p.is_symlink() for p in payload.rglob('*')):
        raise ValueError('The extracted add-in contains a symbolic link.')
    for name in REQUIRED:
        if not (payload / name).is_file():
            raise ValueError('Missing package file: {}'.format(name))
    manifest = json.loads((payload / 'ThreeDPPartPicker.manifest').read_text(encoding='utf-8-sig'))
    if manifest.get('version') != VERSION or manifest.get('id') != '6057bb98-4ea8-4e3c-ad8f-d6fa87d472a7':
        raise ValueError('The package has an unexpected manifest version or identity.')


def known_prefixes(home, explicit=None):
    if explicit:
        return [absolute(explicit)]
    paths = []
    if os.environ.get('WINEPREFIX'):
        paths.append(absolute(os.environ['WINEPREFIX']))
    paths.append(home / '.wine')
    for bottles in (home / '.local/share/bottles/bottles',
                    home / '.var/app/com.usebottles.bottles/data/bottles/bottles'):
        if bottles.is_dir():
            paths.extend(sorted((p for p in bottles.iterdir() if p.is_dir()), key=str))
    return list(dict.fromkeys(paths))


def discover(prefixes):
    paths = []
    for prefix in prefixes:
        users = prefix / 'drive_c/users'
        if not users.is_dir():
            continue
        for user in sorted(users.iterdir(), key=str):
            if not user.is_dir():
                continue
            autodesk = user / 'AppData/Roaming/Autodesk'
            for product in PRODUCTS:
                candidate = autodesk / product / 'API/AddIns'
                if not candidate.parent.parent.is_dir():
                    continue
                try:
                    paths.append(validate_target(candidate))
                except ValueError:
                    pass
    return list(dict.fromkeys(paths))


def fusion_running():
    # Best-effort check only; also require user confirmation that Fusion is closed.
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():
            continue
        try:
            if proc.stat().st_uid != os.getuid():
                continue
            comm = (proc / 'comm').read_text(errors='replace').strip().casefold()
            if re.match(r'^(fusion360|autodeskfusion|autodesk fusion)', comm):
                return True
        except (OSError, PermissionError):
            pass
    return False


def install(payload, addins, check_running=lambda: False):
    """Copy only the add-in into staging; keep other add-ins byte-for-byte untouched."""
    check_payload(payload)
    addins = validate_target(addins)
    dest = addins / ADDIN
    backups = addins.parent / '3DPP-Backups'
    no_links(dest)
    no_links(backups)
    if dest.exists() and not dest.is_dir():
        raise ValueError('A file occupies the 3DPP add-in directory.')
    if check_running():
        raise RuntimeError('Save your designs and fully quit Fusion before installing.')
    addins.mkdir(parents=True, exist_ok=True)
    backup = None
    with tempfile.TemporaryDirectory(prefix='.3dpp-stage-', dir=str(addins.parent)) as folder:
        staged = Path(folder) / ADDIN
        shutil.copytree(payload, staged)
        check_payload(staged)
        if check_running():
            raise RuntimeError('Fusion started during setup; close it before installing.')
        no_links(dest)
        no_links(backups)
        try:
            if dest.is_dir():
                backups.mkdir(exist_ok=True)
                backup = Path(tempfile.mkdtemp(prefix='ThreeDPPartPicker-', dir=str(backups))) / ADDIN
                dest.rename(backup)
            if dest.exists() or dest.is_symlink():
                raise RuntimeError('The 3DPP destination changed during setup.')
            staged.rename(dest)
        except BaseException:
            if backup is not None and backup.is_dir() and not dest.exists() and not dest.is_symlink():
                backup.rename(dest)
            raise
    return dest, backup


def main():
    parser = argparse.ArgumentParser(description='Install 3DPP in an existing Wine/Bottles Fusion installation (experimental).')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--wine-prefix', help='Wine prefix directory, containing drive_c')
    group.add_argument('--addins-dir', help='Full Linux path to the existing Fusion API/AddIns folder')
    parser.add_argument('--list', action='store_true', help='Show discovered destinations without changing anything')
    args = parser.parse_args()
    if not sys.platform.startswith('linux'):
        parser.error('Use the Windows EXE or macOS ZIP on those operating systems.')
    if os.getuid() == 0:
        parser.error('Run as your normal Linux user, not root or sudo.')
    try:
        payload = Path(__file__).resolve().parent / ADDIN
        check_payload(payload)
        candidates = ([validate_target(args.addins_dir)] if args.addins_dir else
                      discover(known_prefixes(Path.home(), args.wine_prefix)))
        if not candidates:
            raise ValueError('No Fusion installation found. Specify --wine-prefix or --addins-dir. Fusion must already work in Wine.')
        print('\n3DP PART PICKER | COM-CONSTRUCT\nLinux / Wine setup v{}'.format(VERSION))
        print('Experimental: Autodesk does not support desktop Fusion natively on Linux.\n')
        for i, candidate in enumerate(candidates, 1):
            print('  {}. {}{}'.format(i, candidate, ' (3DPP already installed)' if (candidate / ADDIN).is_dir() else ''))
        if args.list:
            return 0
        if len(candidates) > 1:
            selection = input('\nChoose the Fusion AddIns location by number: ').strip()
            if not selection.isdecimal() or not 1 <= int(selection) <= len(candidates):
                raise ValueError('Invalid selection. No changes made.')
            selected = candidates[int(selection) - 1]
        else:
            selected = candidates[0]
        if fusion_running():
            raise RuntimeError('Fusion appears to be running. Save your designs and quit it completely.')
        print('\nInstall only 3DPP into:\n  {}'.format(selected / ADDIN))
        print('Existing 3DPP will be backed up; Voron Construct will not be modified.')
        if input('Have you closed Fusion? Install 3DPP now? [y/N] ').strip().lower() not in ('y', 'yes'):
            print('Cancelled. No changes made.')
            return 0
        dest, backup = install(payload, selected, fusion_running)
        print('\nInstalled: {}'.format(dest))
        if backup:
            print('Previous 3DPP backup: {}'.format(backup))
        print('Open Fusion in the same Wine prefix. Look for the green 3DPP toolbar icon.')
        print('Thanks to HARTK, Maple Leaf Makers and all VoronConstruct360 contributors.')
        return 0
    except (OSError, ValueError, RuntimeError, EOFError, KeyboardInterrupt) as exc:
        print('\nSetup stopped: {}'.format(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
