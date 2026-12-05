import os, shutil
from xbmc import translatePath
def exists(p): return os.path.exists(translatePath(p))
def mkdir(p): os.makedirs(translatePath(p), exist_ok=True); return True
mkdirs=mkdir
def copy(a,b):
    b=translatePath(b); os.makedirs(os.path.dirname(b),exist_ok=True); shutil.copy(translatePath(a),b); return True
def delete(p):
    try: os.remove(translatePath(p)); return True
    except OSError: return False
def listdir(p):
    p=translatePath(p); e=os.listdir(p)
    return [d for d in e if os.path.isdir(os.path.join(p,d))],[f for f in e if os.path.isfile(os.path.join(p,f))]
class File:
    def __init__(self,p,mode='r'): self.f=open(translatePath(p), 'w' if 'w' in mode else 'r', encoding='utf-8')
    def read(self): return self.f.read()
    def write(self,s): self.f.write(s); return True
    def close(self): self.f.close()
