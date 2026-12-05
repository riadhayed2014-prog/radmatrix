NOTIFICATION_ERROR=NOTIFICATION_INFO=NOTIFICATION_WARNING='x'
INPUT_ALPHANUM=0
class ListItem:
    def __init__(self,label='',label2='',path='',offscreen=False): self.label=label; self.props={}
    def setArt(self,d): pass
    def setInfo(self,*a): pass
    def _p(self):
        if not hasattr(self,'props'): self.props={}
        return self.props
    def setProperty(self,k,v): self._p()[k]=v
    def getProperty(self,k): return self._p().get(k,'')
    def addContextMenuItems(self,*a,**k): pass
    def setLabel(self,l): self.label=l
    def getLabel(self): return getattr(self,'label','')
    def setPath(self,p): pass
    def addStreamInfo(self,*a): pass
    def setMimeType(self,*a): pass
    def setContentLookup(self,*a): pass
    def setSubtitles(self,*a): pass
    def getVideoInfoTag(self):
        class T:
            def __getattr__(s,n): return lambda *a,**k: None
        return T()
class Dialog:
    def __getattr__(self,n): return lambda *a,**k: None
class DialogProgress(Dialog): pass
class DialogProgressBG(Dialog): pass
_WP={}
class Window:
    def __init__(self,wid=10000,*a): self._wid=wid
    def _d(self): return _WP.setdefault(getattr(self,'_wid',10000),{})
    def getProperty(self,k): return self._d().get(k,'')
    def setProperty(self,k,v): self._d()[k]=v
    def clearProperty(self,k): self._d().pop(k,None)
    def getFocusId(self): return 0
    def getControl(self,i): return Dialog()
class WindowXMLDialog(Window):
    def __init__(self,*a,**k): pass
class WindowDialog(Window): pass
class ControlImage:
    def __init__(self,*a,**k): pass
def getCurrentWindowId(): return 10000
def getCurrentWindowDialogId(): return 9999
