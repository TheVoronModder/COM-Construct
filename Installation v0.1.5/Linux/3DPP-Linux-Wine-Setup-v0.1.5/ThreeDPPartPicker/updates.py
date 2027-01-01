"""Read-only 3DPP release checker. Does not install or execute downloads."""
import json
import platform
import re
import threading
import urllib.request
import webbrowser
from pathlib import Path

REPOSITORY = 'https://github.com/TheVoronModder/COM-Toolheads'
RELEASES_API = 'https://api.github.com/repos/TheVoronModder/COM-Toolheads/releases?per_page=100'
MAX_RESPONSE = 8 * 1024 * 1024
VERSION_RE = re.compile(r'(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})')


def version_tuple(value):
    match = VERSION_RE.fullmatch(value) if isinstance(value, str) else None
    return tuple(int(n) for n in match.groups()) if match else None


def current_version():
    path = Path(__file__).resolve().parent / 'ThreeDPPartPicker.manifest'
    return json.loads(path.read_text(encoding='utf-8-sig'))['version']


def fetch_releases():
    request = urllib.request.Request(RELEASES_API, headers={
        'User-Agent': 'COM-Toolheads-3DPP-Updater',
        'Accept': 'application/vnd.github+json',
    })
    with urllib.request.urlopen(request, timeout=8) as response:
        data = response.read(MAX_RESPONSE + 1)
    if len(data) > MAX_RESPONSE:
        raise ValueError('Release response too large.')
    releases = json.loads(data.decode('utf-8'))
    if not isinstance(releases, list):
        raise ValueError('Unexpected release response.')
    return releases


def select_release(releases, current, system):
    """Filter strictly to stable 3DPP releases and their own uploaded assets."""
    installed = version_tuple(current)
    if installed is None:
        raise ValueError('Invalid installed version.')
    candidates = []
    asset_stem, ext = ('3DPP-Setup', 'exe') if system == 'Windows' else ('3DPP-Fusion-Addin', 'zip')
    for release in releases:
        if not isinstance(release, dict) or release.get('draft') is not False or release.get('prerelease') is not False:
            continue
        tag = release.get('tag_name')
        if not isinstance(tag, str) or not tag.startswith('3dpp-v'):
            continue
        version = tag[len('3dpp-v'):]
        parsed = version_tuple(version)
        if parsed is None:
            continue
        name = '{}-v{}.{}'.format(asset_stem, version, ext)
        url = REPOSITORY + '/releases/download/' + tag + '/' + name
        assets = release.get('assets')
        if not isinstance(assets, list):
            continue
        if not any(isinstance(asset, dict) and asset.get('name') == name and asset.get('state') == 'uploaded'
                   and isinstance(asset.get('size'), int) and asset['size'] > 0
                   and asset.get('browser_download_url') == url for asset in assets):
            continue
        candidates.append((parsed, version, name, url, REPOSITORY + '/releases/tag/' + tag))
    if not candidates:
        return {'state': 'unpublished', 'message': 'No published 3DPP release for this platform yet.'}
    parsed, version, name, url, notes = max(candidates, key=lambda item: item[0])
    if parsed <= installed:
        return {'state': 'current', 'latest': version, 'message': 'No newer published 3DPP version found.'}
    return {'state': 'available', 'latest': version, 'assetName': name, 'downloadUrl': url, 'releaseUrl': notes,
            'message': '3DPP v{} is available. Download, close Fusion, then install (Mac: extract ZIP and run Install 3DPP.command).'.format(version)}


class UpdateChecker:
    def __init__(self, version=None, system=None, fetch=None):
        self.version = version or current_version()
        self.system = system or platform.system()
        self.fetch = fetch or fetch_releases
        self.lock = threading.Lock()
        self.closed = False
        self.result = {'state': 'idle', 'message': 'Update check not started.'}

    def snapshot(self):
        with self.lock:
            return dict(self.result, ok=True, installed=self.version)

    def start(self):
        # Only one request at a time. A worker never calls the Fusion API.
        with self.lock:
            if self.closed:
                return dict(self.result, ok=True, installed=self.version)
            if self.result['state'] == 'checking':
                return dict(self.result, ok=True, installed=self.version)
            self.result = {'state': 'checking', 'message': 'Checking GitHub for plugin updates...'}
        try:
            threading.Thread(target=self._check, name='3DPP-update-check', daemon=True).start()
        except Exception:
            with self.lock:
                self.result = {'state': 'error', 'message': 'Unable to start the update check. Try again.'}
        return self.snapshot()

    def _check(self):
        with self.lock:
            if self.closed:
                return
        try:
            result = select_release(self.fetch(), self.version, self.system)
        except Exception:
            result = {'state': 'error', 'message': 'Could not check GitHub. Current plugin and CAD library remain available.'}
        with self.lock:
            if not self.closed:
                self.result = result

    def close(self):
        # urllib cannot interrupt a request safely from another thread. Discard
        # any in-flight result; the existing bounded request can finish on its
        # own without keeping Fusion or the palette open.
        with self.lock:
            self.closed = True
            self.result = {'state': 'closed', 'message': 'Update checker unloaded.'}

    def open(self, destination):
        data = self.snapshot()
        if destination == 'notes':
            url = data.get('releaseUrl') or REPOSITORY + '/releases'
        elif destination == 'download' and data['state'] == 'available':
            url = data['downloadUrl']
        else:
            raise ValueError('No newer 3DPP download is available.')
        if not webbrowser.open(url, new=2):
            raise RuntimeError('Could not open your browser. Visit COM-Toolheads releases on GitHub.')
        return {'ok': True, 'message': ('Download opened in your browser. Save your design and close Fusion before installing.'
                                      if destination == 'download' else 'Opened COM-Toolheads releases.')}
