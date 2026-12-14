# -*- coding: utf-8 -*-
import re
import random
import string
from resources.lib.handler.requestHandler import cRequestHandler
from resources.lib.parser import cParser
from resources.hosters.hoster import iHoster
from resources.lib.comaddon import VSlog

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'


class cHoster(iHoster):

    def __init__(self):
        iHoster.__init__(self, 'playmogo', 'PlayMogo')

    def _getMediaLinkForGuest(self):
        VSlog(self._url)
        api_call = ''

        oRequest = cRequestHandler(self._url)
        oRequest.addHeaderEntry('User-Agent', UA)
        sHtmlContent = oRequest.request()

        # 1. DoodStream pattern: pass_md5
        m = re.search(r'(/pass_md5/[^"\'\s]+)', sHtmlContent)
        if m:
            pass_path = m.group(1)
            base = re.match(r'(https?://[^/]+)', self._url).group(1)
            pass_url = base + pass_path

            oReq2 = cRequestHandler(pass_url)
            oReq2.addHeaderEntry('User-Agent', UA)
            oReq2.addHeaderEntry('Referer', self._url)
            token = oReq2.request()

            if token:
                rand_str = ''.join(random.choices(string.ascii_letters + string.digits, k=10))
                api_call = token.strip() + rand_str + '?token=' + token.strip()
                # DoodStream usually requires the final URL to be formed like:
                # https://domain/pass_md5/xxx?token=yyy + random10chars + ?token=yyy
                # But common implementations just return token + random + '?token=' + token
                return True, api_call + '|User-Agent=' + UA + '&Referer=' + self._url

        # 2. Fallback: direct source/m3u8/mp4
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