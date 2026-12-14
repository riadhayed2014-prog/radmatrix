# -*- coding: utf-8 -*-
import re, random, string
from resources.lib.handler.requestHandler import cRequestHandler
from resources.lib.parser import cParser
from resources.hosters.hoster import iHoster
from resources.lib.packer import cPacker

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'

class cHoster(iHoster):

    def __init__(self):
        iHoster.__init__(self, 'fastvid', 'FastVid')

    def _getMediaLinkForGuest(self):
        oRequest = cRequestHandler(self._url)
        oRequest.addHeaderEntry('User-Agent', UA)
        sHtmlContent = oRequest.request()

        # DoodStream pass_md5 flow
        m = re.search(r'(/pass_md5/[^"\'\s]+)', sHtmlContent)
        if m:
            base = re.match(r'(https?://[^/]+)', self._url).group(1)
            oReq2 = cRequestHandler(base + m.group(1))
            oReq2.addHeaderEntry('User-Agent', UA)
            oReq2.addHeaderEntry('Referer', self._url)
            token = oReq2.request().strip()
            if token:
                rand = ''.join(random.choices(string.ascii_letters + string.digits, k=10))
                api_call = token + rand + '?token=' + token
                return True, api_call + '|Referer=' + self._url + '&User-Agent=' + UA

        # P.A.C.K.E.R. unpack fallback
        oParser = cParser()
        aResult = oParser.parse(sHtmlContent, r'(eval\(function\(p,a,c,k,e(?:.|\s)+?\)\)\s*)<\/script>')
        if aResult[0]:
            sHtmlContent = cPacker().unpack(aResult[1][0])

        for pat in [r'sources:\s*\[\{file:\s*["\']([^"\']+)["\']',
                    r'file:\s*["\']([^"\']+\.(?:mp4|m3u8)[^"\']*)["\']']:
            aResult = oParser.parse(sHtmlContent, pat)
            if aResult[0]:
                api_call = aResult[1][0]
                if api_call.startswith('//'):
                    api_call = 'https:' + api_call
                return True, api_call + '|Referer=' + self._url + '&User-Agent=' + UA

        return False, False