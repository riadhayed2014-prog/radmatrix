import os, re, xml.dom.minidom as m
ADDON_DIR=os.environ['MOCK_ADDON_DIR']; USERDATA=os.environ['MOCK_USERDATA']
_settings={}
def _defaults():
    d={}
    for s in m.parse(os.path.join(ADDON_DIR,'resources','settings.xml')).getElementsByTagName('setting'):
        if s.getAttribute('id'): d[s.getAttribute('id')]=s.getAttribute('default')
    return d
_strings=None
def _load_strings():
    global _strings
    _strings={}
    txt=open(os.path.join(ADDON_DIR,'resources','language','English','strings.po'),encoding='utf-8').read()
    for ctx,mid in re.findall(r'msgctxt "#(\d+)"\s*\nmsgid "(.*)"',txt): _strings[int(ctx)]=mid
class Addon:
    def __init__(self,id='plugin.video.radmatrix'):
        self.id=id
        if not _settings: _settings.update(_defaults())
    def getSetting(self,k): return _settings.get(k,'')
    def getSettingBool(self,k): return _settings.get(k,'')=='true'
    def getSettingInt(self,k):
        try: return int(_settings.get(k,0))
        except: return 0
    def setSetting(self,k,v): _settings[k]=str(v)
    def getLocalizedString(self,i):
        if _strings is None: _load_strings()
        return _strings.get(int(i),'')
    def getAddonInfo(self,k):
        return {'id':self.id,'path':ADDON_DIR,'profile':USERDATA+'/addon_data/'+self.id,'name':'RADMatrix','version':'1.0.0','icon':ADDON_DIR+'/icon.png'}.get(k,'')
    def openSettings(self): pass
