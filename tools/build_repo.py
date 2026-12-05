#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Builds the RADMatrix Kodi repository into the docs/ folder (served by GitHub Pages).

Run it after changing addon code or bumping a version, then commit and push.
(Changing only sites.json does not need a build: the addon reads sites.json
straight from GitHub.)

It does:
  * writes repository.radmatrix/addon.xml with the URLs from tools/repo_config.json
  * sets the addon's default "Online sites list URL" to the sites.json in your repo
  * zips each addon into docs/<addon id>/<addon id>-<version>.zip (old versions removed)
  * writes docs/addons.xml and docs/addons.xml.md5 (what Kodi reads to find updates)
  * writes index.html pages listing every file of docs/ and its folders, so docs/ works
    as a Kodi "source" (Kodi caches a browsed listing and ignores files missing from it)
  * copies the addon zip to dist/ as well
"""
from __future__ import print_function

import glob
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile
import xml.dom.minidom

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
DOCS = os.path.join(PROJECT, 'docs')
DIST = os.path.join(PROJECT, 'dist')
PLUGIN_ID = 'plugin.video.radmatrix'
REPO_ID = 'repository.radmatrix'
ADDONS = [PLUGIN_ID, REPO_ID]
SKIP_DIRS = {'__pycache__', '.git', '.idea', '.vscode'}
SKIP_FILES = {'Thumbs.db', 'desktop.ini', '.DS_Store'}
ZIP_DATE = (2020, 1, 1, 0, 0, 0)   # fixed date: an unchanged addon gives an identical zip

REPO_XML = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<addon id="{repo_id}" name="RADMatrix Repository" version="{version}" provider-name="RAD">
    <extension point="xbmc.addon.repository" name="RADMatrix Repository">
        <dir>
            <info compressed="false">{pages}addons.xml</info>
            <checksum>{pages}addons.xml.md5</checksum>
            <datadir zip="true">{pages}</datadir>
        </dir>
        <!-- ResolveURL and its helpers, needed by RADMatrix -->
        <dir>
            <info compressed="false">https://raw.githubusercontent.com/Gujal00/smrzips/master/addons.xml</info>
            <checksum>https://raw.githubusercontent.com/Gujal00/smrzips/master/addons.xml.md5</checksum>
            <datadir zip="true">https://raw.githubusercontent.com/Gujal00/smrzips/master/zips/</datadir>
        </dir>
    </extension>
    <extension point="xbmc.addon.metadata">
        <summary lang="en_GB">RADMatrix repository</summary>
        <description lang="en_GB">Installs and updates the RADMatrix addon.</description>
        <platform>all</platform>
        <assets>
            <icon>icon.png</icon>
            <fanart>fanart.jpg</fanart>
        </assets>
    </extension>
</addon>
'''

INDEX_HTML = '''<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>RADMatrix Kodi repository</title></head>
<body>
<h1>RADMatrix Kodi repository</h1>
<p>Add this address as a source in Kodi (File manager &gt; Add source), then use Add-ons &gt; Install from zip file.</p>
{links}
</body>
</html>
'''


def load_config():
    with open(os.path.join(HERE, 'repo_config.json'), encoding='utf-8') as f:
        cfg = json.load(f)
    cfg['pages'] = 'https://%s.github.io/%s/' % (cfg['github_user'].lower(), cfg['repo'])
    cfg['raw_sites'] = 'https://raw.githubusercontent.com/%s/%s/%s/%s/resources/sites.json' % (
        cfg['github_user'], cfg['repo'], cfg['branch'], PLUGIN_ID)
    return cfg


def write_if_changed(path, text, newline='\n'):
    data = text.replace('\r\n', '\n').replace('\n', newline).encode('utf-8')
    if os.path.exists(path) and open(path, 'rb').read() == data:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)
    return True


def prepare_repository_addon(cfg):
    d = os.path.join(PROJECT, REPO_ID)
    os.makedirs(d, exist_ok=True)
    changed = write_if_changed(os.path.join(d, 'addon.xml'),
                               REPO_XML.format(repo_id=REPO_ID, version=cfg['repository_addon_version'],
                                               pages=cfg['pages']))
    for asset in ('icon.png', 'fanart.jpg'):
        src = os.path.join(PROJECT, PLUGIN_ID, asset)
        dst = os.path.join(d, asset)
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)
    return changed


def set_sites_url_default(cfg):
    """Make the addon's default 'Online sites list URL' point at this repo's sites.json."""
    path = os.path.join(PROJECT, PLUGIN_ID, 'resources', 'settings.xml')
    raw = open(path, 'rb').read().decode('utf-8')
    new = re.sub(r'(<setting id="sites_update_url"[^>]*default=")[^"]*(")',
                 lambda m: m.group(1) + cfg['raw_sites'] + m.group(2), raw)
    if new != raw:
        with open(path, 'wb') as f:
            f.write(new.encode('utf-8'))
        return True
    return False


def addon_version(addon_dir):
    doc = xml.dom.minidom.parse(os.path.join(addon_dir, 'addon.xml'))
    node = doc.getElementsByTagName('addon')[0]
    return node.getAttribute('id'), node.getAttribute('version')


def make_zip(addon_id, src_dir, zip_path):
    tmp = zip_path + '.tmp'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for root, dirs, files in os.walk(src_dir):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                if name in SKIP_FILES:
                    continue
                full = os.path.join(root, name)
                rel = os.path.relpath(full, src_dir).replace(os.sep, '/')
                info = zipfile.ZipInfo('%s/%s' % (addon_id, rel), ZIP_DATE)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                with open(full, 'rb') as f:
                    z.writestr(info, f.read())
    if os.path.exists(zip_path) and open(zip_path, 'rb').read() == open(tmp, 'rb').read():
        os.remove(tmp)
        return False
    os.replace(tmp, zip_path)
    return True


def write_listings(top):
    """index.html in docs/ and every subfolder, listing EVERY file and subfolder.
    Kodi caches the listing of a source folder it has browsed and treats any file
    missing from that listing as non-existent (e.g. addons.xml.md5), so the
    listings must be complete."""
    for root, dirs, files in os.walk(top):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.'))
        entries = ['%s/' % d for d in dirs] + sorted(
            f for f in files if f != 'index.html' and not f.startswith('.'))
        links = '\n'.join('<a href="%s">%s</a><br>' % (e, e) for e in entries)
        write_if_changed(os.path.join(root, 'index.html'), INDEX_HTML.format(links=links))


def addon_xml_body(addon_dir):
    text = open(os.path.join(addon_dir, 'addon.xml'), 'rb').read().decode('utf-8-sig')
    text = re.sub(r'^\s*<\?xml[^>]*\?>\s*', '', text).replace('\r\n', '\n').rstrip()
    return text


def main():
    cfg = load_config()
    print('GitHub repo : https://github.com/%s/%s (branch %s)' % (cfg['github_user'], cfg['repo'], cfg['branch']))
    print('Kodi source : %s' % cfg['pages'])
    print('Sites list  : %s' % cfg['raw_sites'])
    print()
    if prepare_repository_addon(cfg):
        print('* repository.radmatrix/addon.xml written (if its URLs changed, raise repository_addon_version)')
    if set_sites_url_default(cfg):
        print('* addon setting "Online sites list URL" now defaults to your repo (raise the addon version)')

    os.makedirs(DOCS, exist_ok=True)
    bodies, root_zips = [], []
    for addon_id in ADDONS:
        src = os.path.join(PROJECT, addon_id)
        aid, ver = addon_version(src)
        if aid != addon_id:
            sys.exit('addon.xml id "%s" does not match folder %s' % (aid, addon_id))
        outdir = os.path.join(DOCS, addon_id)
        os.makedirs(outdir, exist_ok=True)
        zname = '%s-%s.zip' % (addon_id, ver)
        zpath = os.path.join(outdir, zname)
        for old in glob.glob(os.path.join(outdir, addon_id + '-*.zip')):
            if os.path.basename(old) != zname:
                os.remove(old)
                print('  removed old %s' % os.path.relpath(old, PROJECT))
        changed = make_zip(addon_id, src, zpath)
        print('%s %s  %s' % ('* built  ' if changed else '  same   ', os.path.relpath(zpath, PROJECT),
                              '(%d KB)' % (os.path.getsize(zpath) // 1024)))
        for asset in ('icon.png', 'fanart.jpg'):
            if os.path.exists(os.path.join(src, asset)):
                shutil.copy2(os.path.join(src, asset), os.path.join(outdir, asset))
        for old in glob.glob(os.path.join(DOCS, addon_id + '-*.zip')):
            if os.path.basename(old) != zname:
                os.remove(old)
        if addon_id == REPO_ID:
            # the (small) repository zip also sits at the top of the source
            shutil.copy2(zpath, os.path.join(DOCS, zname))
            root_zips.append(zname)
        bodies.append(addon_xml_body(src))
        if addon_id == PLUGIN_ID:
            os.makedirs(DIST, exist_ok=True)
            shutil.copy2(zpath, os.path.join(DIST, zname))

    addons_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n%s\n</addons>\n' % '\n'.join(bodies)
    xml.dom.minidom.parseString(addons_xml.encode('utf-8'))      # fails loudly if invalid
    write_if_changed(os.path.join(DOCS, 'addons.xml'), addons_xml)
    md5 = hashlib.md5(open(os.path.join(DOCS, 'addons.xml'), 'rb').read()).hexdigest()
    write_if_changed(os.path.join(DOCS, 'addons.xml.md5'), md5)
    write_if_changed(os.path.join(DOCS, '.nojekyll'), '')
    write_listings(DOCS)
    print('  docs/addons.xml  md5 %s' % md5)
    print()
    print('Done. Now commit and push (git add -A, git commit, git push).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
