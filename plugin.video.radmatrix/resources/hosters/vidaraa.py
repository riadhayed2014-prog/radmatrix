# -*- coding: utf-8 -*-
from resources.lib.handler.requestHandler import cRequestHandler
from resources.lib.parser import cParser
from resources.hosters.hoster import iHoster
from resources.lib.packer import cPacker

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

class cHoster(iHoster):

    def __init__(self):
        iHoster.__init__(self, 'vidaraa', 'Vidaraa')

    def _getMediaLinkForGuest(self):
        oRequest = cRequestHandler(self._url)
        oRequest.addHeaderEntry('User-Agent', UA)
        sHtmlContent = oRequest.request()

        oParser = cParser()
        aResult = oParser.parse(sHtmlContent, r'(eval\(function\(p,a,c,k,e(?:.|\s)+?\)\)\s*)<\/script>')
        if aResult[0]:
            sHtmlContent = cPacker().unpack(aResult[1][0])

        for pat in [r'file:\s*["\']([^"\']+\.(?:mp4|m3u8)[^"\']*)["\']',
                    r'sources:\s*\[\{file:\s*["\']([^"\']+)["\']',
                    r'"hls"\s*:\s*"([^"]+)"']:
            aResult = oParser.parse(sHtmlContent, pat)
            if aResult[0]:
                api_call = aResult[1][0]
                if api_call.startswith('//'):
                    api_call = 'https:' + api_call
                return True, api_call + '|Referer=' + self._url + '&User-Agent=' + UA

        return False, False