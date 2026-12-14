# -*- coding: utf-8 -*-
# vStream https://github.com/Kodi-vStream/venom-xbmc-addons
import json
import re
from resources.lib.handler.requestHandler import cRequestHandler
from resources.lib.parser import cParser
from resources.hosters.hoster import iHoster
from resources.lib.comaddon import VSlog

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'


def _safe_decode(data):
    if isinstance(data, bytes):
        try:
            return data.decode('utf-8')
        except UnicodeDecodeError:
            return data.decode('utf-8', errors='ignore')
    return data


class cHoster(iHoster):

    def __init__(self):
        iHoster.__init__(self, 'ok_ru', 'OK.ru')

    def setUrl(self, url):
        url = url.replace('/video/', '/videoembed/')
        super(cHoster, self).setUrl(url)

    def _getMediaLinkForGuest(self):
        VSlog(self._url)
        api_call = ''

        oRequest = cRequestHandler(self._url)
        oRequest.addHeaderEntry('User-Agent', UA)
        sHtmlContent = _safe_decode(oRequest.request())

        # 1. Check for embedded JSON data (new OK.ru layout)
        # OK.ru often stores video metadata inside JSON blocks
        data = None
        m_json = re.search(r'data-options="([^"]+)"', sHtmlContent)
        if m_json:
            try:
                raw = m_json.group(1).replace('&quot;', '"')
                data = json.loads(raw)
            except Exception:
                data = None

        if not data:
            # Try locating JSON inside script tags
            for m in re.finditer(r'\{[^{}]*"metadata"[^{}]*\}', sHtmlContent):
                try:
                    data = json.loads(m.group(0))
                    break
                except Exception:
                    continue

        # 2. Extract video URLs from JSON if present
        if data:
            def _find_urls(obj):
                urls = []
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        if k in ('url', 'videoUrl', 'hls', 'mp4') and isinstance(v, str) and v.startswith('http'):
                            urls.append(v)
                        else:
                            urls.extend(_find_urls(v))
                elif isinstance(obj, list):
                    for item in obj:
                        urls.extend(_find_urls(item))
                return urls

            urls = _find_urls(data)
            if urls:
                api_call = urls[0]

        # 3. Fallback: regex for video URLs in raw HTML
        if not api_call:
            patterns = [
                r'"videoUrl"\s*:\s*"([^"]+)"',
                r'"hls"\s*:\s*"([^"]+)"',
                r'"url"\s*:\s*"([^"]+\.mp4[^"]*)"',
                r'<source[^>]+src="([^"]+)"',
                r'file\s*:\s*["\']([^"\']+\.(?:mp4|m3u8)[^"\']*)["\']',
            ]
            oParser = cParser()
            for pat in patterns:
                aResult = oParser.parse(sHtmlContent, pat)
                if aResult[0]:
                    api_call = aResult[1][0]
                    break

        if api_call:
            api_call = api_call.replace('\\/', '/')
            if api_call.startswith('//'):
                api_call = 'https:' + api_call
            return True, api_call + '|User-Agent=' + UA + '&Referer=' + self._url

        return False, False
        