# -*- coding: utf-8 -*-
import re
from resources.lib.handler.requestHandler import cRequestHandler
from resources.lib.parser import cParser
from resources.hosters.hoster import iHoster
from resources.lib.comaddon import VSlog

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'

def _unpack_js(packed):
    """Pure-python P.A.C.K.E.R. unpacker."""
    try:
        # Extract the packed string, radix, and count
        m = re.search(r"eval\(function\(p,a,c,k,e,[rd]\)\{.*?\}\('([^']+)',(\d+),(\d+),'([^']+)'\.split\('\|'\)", packed, re.DOTALL)
        if not m:
            return packed

        payload = m.group(1)
        radix = int(m.group(2))
        count = int(m.group(3))
        symtab = m.group(4).split('|')

        def base_encode(c, radix):
            chars = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
            if c < radix:
                return chars[c]
            return base_encode(c // radix, radix) + chars[c % radix]

        def replace_token(match):
            word = match.group(0)
            if word == '':
                return ''
            c = int(word, radix) if word.isdigit() or (radix > 10 and all(ch in '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'[:radix] for ch in word)) else None
            try:
                # Parse word as base-radix number
                c = int(word, radix)
            except ValueError:
                return word
            if c < count and symtab[c]:
                return symtab[c]
            return base_encode(c, radix)

        # Replace \b\w+\b tokens
        unpacked = re.sub(r'\b\w+\b', replace_token, payload)
        return unpacked
    except Exception as e:
        VSlog('m1xdrop unpack error: %s' % e)
        return packed


class cHoster(iHoster):

    def __init__(self):
        iHoster.__init__(self, 'm1xdrop', 'M1XDrop')

    def _getMediaLinkForGuest(self):
        VSlog(self._url)
        api_call = ''

        oRequest = cRequestHandler(self._url)
        oRequest.addHeaderEntry('User-Agent', UA)
        sHtmlContent = oRequest.request()

        # 1. Try to find P.A.C.K.E.R. eval block
        m = re.search(r"eval\(function\(p,a,c,k,e,[rd]\).*?\)\)", sHtmlContent, re.DOTALL)
        if m:
            decoded = _unpack_js(m.group(0))
            sPattern = r'MDCore\.wurl\s*=\s*"([^"]+)"'
            aResult = cParser().parse(decoded, sPattern)
            if aResult[0]:
                api_call = aResult[1][0]

        # 2. Direct MDCore.wurl search (unpacked)
        if not api_call:
            sPattern = r'MDCore\.wurl\s*=\s*"([^"]+)"'
            aResult = cParser().parse(sHtmlContent, sPattern)
            if aResult[0]:
                api_call = aResult[1][0]

        # 3. Fallback: direct .mp4 or .m3u8 in source
        if not api_call:
            sPattern = r'(?:file|src|url)\s*[:=]\s*["\']([^"\']+\.(?:mp4|m3u8)[^"\']*)["\']'
            aResult = cParser().parse(sHtmlContent, sPattern)
            if aResult[0]:
                api_call = aResult[1][0]

        if api_call:
            if api_call.startswith('//'):
                api_call = 'https:' + api_call
            return True, api_call + '|User-Agent=' + UA + '&Referer=' + self._url

        return False, False