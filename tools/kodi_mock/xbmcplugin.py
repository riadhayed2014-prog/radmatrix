ITEMS=[]; ENDED=[]
SORT_METHOD_NONE=SORT_METHOD_TITLE=SORT_METHOD_LABEL=SORT_METHOD_EPISODE=SORT_METHOD_VIDEO_YEAR=0
def addDirectoryItem(handle,url,listitem,isFolder=False,totalItems=0): ITEMS.append((getattr(listitem,"label",""),url)); return True
def addDirectoryItems(handle,items,totalItems=0):
    for u,li,f in items: ITEMS.append((getattr(li,"label",""),u))
    return True
def endOfDirectory(*a,**k): ENDED.append(True)
def setContent(*a,**k): pass
def setPluginCategory(*a,**k): pass
def addSortMethod(*a,**k): pass
def setResolvedUrl(*a,**k): pass
def setProperty(*a,**k): pass
