import os, sys
LOGNOTICE=LOGINFO=LOGDEBUG=LOGWARNING=LOGERROR=LOGFATAL=0
ADDON_DIR=os.environ['MOCK_ADDON_DIR']; USERDATA=os.environ['MOCK_USERDATA']
LOG=[]
def log(msg, level=0): LOG.append(str(msg))
def getInfoLabel(x):
    return {'system.buildversion':'21.2 (21.2.0) Git:20241230','System.BuildVersion':'21.2 (21.2.0)'}.get(x,'')
def getCondVisibility(x): return False
def executebuiltin(*a,**k): LOG.append('BUILTIN '+str(a))
def executeJSONRPC(q):
    import json
    if 'Profiles.GetCurrentProfile' in q: return json.dumps({'result':{'label':'Master user'}})
    return json.dumps({'result':{}})
def sleep(ms): pass
def getSkinDir(): return 'skin.estuary'
def getLanguage(*a,**k): return 'English'
def translatePath(p):
    p=p.replace('special://home/addons/plugin.video.radmatrix',ADDON_DIR)
    p=p.replace('special://home/userdata',USERDATA).replace('special://userdata',USERDATA)
    p=p.replace('special://profile',USERDATA).replace('special://temp',USERDATA+'/temp').replace('special://home',USERDATA+'/home')
    return p
class Monitor:
    def abortRequested(self): return True
    def waitForAbort(self,t=0): return True
class Player:
    def __init__(self,*a,**k): pass
    def isPlaying(self): return False
class Keyboard:
    def __init__(self,*a,**k): pass
