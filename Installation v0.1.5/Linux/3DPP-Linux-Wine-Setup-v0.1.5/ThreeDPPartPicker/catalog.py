"""3DPP catalog: independent, read-only public repository client.

Uses only COM-Toolheads and COM-Construct. No personal access tokens or Voron
Construct configuration are read, stored or shared.
"""
import csv
import hashlib
import io
import json
import math
import re
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEIGHTS = 'https://raw.githubusercontent.com/TheVoronModder/COM-Toolheads/main/'
MODELS = 'https://raw.githubusercontent.com/TheVoronModder/COM-Construct/main/'
TREE = 'https://api.github.com/repos/TheVoronModder/COM-Construct/git/trees/main?recursive=1'
GITHUB = 'https://github.com/TheVoronModder/COM-Construct'
MAX_DOWNLOAD = 200 * 1024 * 1024


def safe_path(value, extensions):
    value = (value or '').strip().replace('\\', '/')
    if not value or value.startswith('/') or ':' in value or '\x00' in value:
        return ''
    if any(x in ('', '.', '..') for x in value.split('/')):
        return ''
    if not value.lower().endswith(extensions):
        return ''
    return value


def model_url(path):
    value = safe_path(path, ('.f3d', '.f3z'))
    if not value:
        raise ValueError('Invalid native Fusion archive path.')
    return MODELS + urllib.parse.quote(value, safe='/')


def browser_url(path):
    value = safe_path(path, ('.f3d', '.f3z'))
    if not value:
        raise ValueError('Invalid native Fusion archive path.')
    return GITHUB + '/blob/main/' + urllib.parse.quote(value, safe='/')


def read_url(url, maximum=8 * 1024 * 1024):
    request = urllib.request.Request(url, headers={'User-Agent': 'COM-Toolheads-3DPP/0.1', 'Accept': 'application/json, text/csv, */*'})
    with urllib.request.urlopen(request, timeout=12) as response:
        result = response.read(maximum + 1)
    if len(result) > maximum:
        raise ValueError('Public catalog response exceeds the allowed size.')
    return result


def valid_mass(value):
    try:
        mass = float(value)
        if math.isfinite(mass) and 0 < mass < 1000000:
            return mass
    except (ValueError, TypeError):
        pass
    return None


def parse_weights(text):
    reader = csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
    required = {'id', 'component', 'category', 'mass_g', 'evidence', 'fusion_file', 'thumbnail_file'}
    if not reader.fieldnames or not required.issubset(reader.fieldnames):
        raise ValueError('weights.csv does not contain the required columns.')
    output = []
    ids = set()
    for row in reader:
        identifier = (row.get('id') or '').strip()
        name = (row.get('component') or '').strip()
        if not identifier or not name or identifier in ids:
            continue
        ids.add(identifier)
        model = safe_path(row.get('fusion_file'), ('.f3d', '.f3z'))
        thumb = safe_path(row.get('thumbnail_file'), ('.png', '.jpg', '.jpeg', '.webp'))
        if thumb and not thumb.startswith('thumbnails/'):
            thumb = ''
        grams = valid_mass(row.get('mass_g'))
        evidence = (row.get('evidence') or '').strip().lower()
        if evidence not in ('measured', 'manufacturer', 'cad', 'reported', 'pending'):
            evidence = 'reported' if grams is not None else 'pending'
        if grams is None:
            evidence = 'pending'
        output.append({'id': identifier, 'name': name, 'category': (row.get('category') or 'Other').strip(),
                       'grams': grams, 'evidence': evidence, 'model': model, 'thumbnail': thumb,
                       'part_number': (row.get('part_number') or '').strip(), 'details': (row.get('source_details') or '').strip()})
    if not output:
        raise ValueError('The public weight database is empty.')
    return output


class Catalog:
    def __init__(self):
        self.weights = parse_weights((ROOT / 'data' / 'weights.csv').read_text(encoding='utf-8-sig'))
        self.paths = set(filter(None, (safe_path(p, ('.f3d', '.f3z')) for p in json.loads((ROOT / 'data' / 'cad_paths.json').read_text(encoding='utf-8-sig')))))
        self.source = 'Included catalog snapshot'
        self.note = 'Refresh to check the published COM-Construct and weights repositories.'

    def refresh(self):
        updated, errors = [], []
        try:
            text = read_url(WEIGHTS + 'weights.csv').decode('utf-8-sig')
            self.weights = parse_weights(text)
            updated.append('weights.csv')
        except Exception as exc:
            errors.append('Weights: ' + str(exc))
        try:
            result = json.loads(read_url(TREE).decode('utf-8'))
            if not isinstance(result.get('tree'), list) or result.get('truncated'):
                raise ValueError('The GitHub tree response was incomplete.')
            paths = {safe_path(item.get('path'), ('.f3d', '.f3z')) for item in result['tree'] if item.get('type') == 'blob'}
            self.paths = {p for p in paths if p}
            updated.append('COM-Construct')
        except Exception as exc:
            errors.append('CAD library: ' + str(exc))
        self.source = 'Live GitHub catalog' if len(updated) == 2 else ('Partially refreshed catalog' if updated else 'Last available catalog')
        self.note = ('Updated ' + ', '.join(updated) + '. ' if updated else '') + ('Keeping available data. ' + ' | '.join(errors) if errors else 'No API token required for this public library.')
        return self.payload()

    def parts(self):
        items = []
        matched = set()
        for row in self.weights:
            item = dict(row)
            item['available'] = bool(item['model']) and item['model'] in self.paths
            if item['model']:
                matched.add(item['model'])
            if item['thumbnail']:
                file = ROOT / 'data' / item['thumbnail']
                # Only load known relative assets inside this add-in, or a public image URL.
                item['thumbnail'] = 'data/' + item['thumbnail'] if file.is_file() else WEIGHTS + urllib.parse.quote(item['thumbnail'], safe='/')
            items.append(item)
        # Include unmatched CAD files, but never infer a measured mass from a similar filename.
        for model in sorted(self.paths - matched, key=str.lower):
            components = model.split('/')
            items.append({'id': 'cad-' + hashlib.sha1(model.encode('utf-8')).hexdigest()[:18],
                          'name': Path(components[-1]).stem, 'category': 'CAD only', 'grams': None,
                          'evidence': 'pending', 'model': model, 'available': True, 'thumbnail': '',
                          'part_number': '', 'details': 'Native CAD archive; no verified mass match.'})
        return items

    def payload(self):
        parts = self.parts()
        return {'ok': True, 'parts': parts, 'source': self.source, 'note': self.note,
                'nativeCount': sum(1 for p in parts if p['available']), 'measuredCount': sum(1 for p in parts if p['evidence'] == 'measured' and p['grams'] is not None)}

    def find(self, identifier):
        return next((p for p in self.parts() if p['id'] == identifier), None)

    def download_f3d(self, identifier, folder):
        part = self.find(identifier)
        if not part or not part['available'] or not part['model'].lower().endswith('.f3d'):
            raise ValueError('This component does not have a published .f3d archive available for insertion.')
        # Filename comes from a validated Git tree path, and is used only under a private temp folder.
        basename = part['model'].split('/')[-1]
        if not re.fullmatch(r'[^<>:"/\\|?*\x00-\x1f]+\.f3d', basename, re.I):
            basename = 'COM-Part.f3d'
        destination = Path(folder) / basename
        request = urllib.request.Request(model_url(part['model']), headers={'User-Agent': 'COM-Toolheads-3DPP/0.1'})
        total = 0
        with urllib.request.urlopen(request, timeout=20) as response, destination.open('wb') as out:
            while True:
                block = response.read(65536)
                if not block:
                    break
                total += len(block)
                if total > MAX_DOWNLOAD:
                    raise ValueError('Fusion archive exceeds the 200 MB download limit.')
                out.write(block)
        if not zipfile.is_zipfile(destination):
            raise ValueError('The published file is not a valid native Fusion archive (it may be a Git LFS pointer).')
        return part, destination
