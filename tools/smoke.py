"""Offline smoke test for RADMatrix using a mocked Kodi API.
Usage (from the project folder):
    python tools/smoke.py plugin.video.radmatrix ""
    python tools/smoke.py plugin.video.radmatrix "?site=globalSources&function=globalSources"
Needs Python 3 with: pip install requests beautifulsoup4 six
"""
import os, sys, runpy, traceback, tempfile
addon_dir=os.path.abspath(sys.argv[1]); query=sys.argv[2] if len(sys.argv)>2 else ''
os.environ['MOCK_ADDON_DIR']=addon_dir; os.environ.setdefault('MOCK_USERDATA',os.path.join(tempfile.gettempdir(),'radmatrix_userdata'))
os.makedirs(os.path.join(os.environ['MOCK_USERDATA'],'addon_data','plugin.video.radmatrix'),exist_ok=True)
sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'kodi_mock'), addon_dir]
os.chdir(addon_dir)
sys.argv=['plugin://plugin.video.radmatrix/','1',query]
import xbmc, xbmcplugin
try:
    runpy.run_path(os.path.join(addon_dir,'default.py'), run_name='__main__')
except SystemExit: pass
except Exception: traceback.print_exc()
print('ITEMS:', len(xbmcplugin.ITEMS), 'endOfDirectory:', bool(xbmcplugin.ENDED))
for l,u in xbmcplugin.ITEMS[:40]: print('  -', l, '|', u[:90])
errs=[l for l in xbmc.LOG if 'rror' in l or 'Traceback' in l or 'Cannot import' in l or 'Detail' in l]
print('log errors:', errs[:10])
