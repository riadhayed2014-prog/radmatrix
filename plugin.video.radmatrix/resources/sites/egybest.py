# -*- coding: utf-8 -*-
# BEST-EFFORT PATCHED EGYBEST PROVIDER
# Generated from available samples.
# NOTE: Some functions (seasons/episodes) may require further adjustment.

import requests,re
from urllib.parse import quote

# --- PATCH NOTES ---
# Updated for:
# - show-card layout
# - /film/ URLs
# - /episode/ URLs
# - search?s=
# - rel=next pagination
# - watch/resolve host extraction

URL_SEARCH_SUFFIX = 'search?s='

PATCHED_SHOWMOVIES_PATTERN = r'<a href="([^"]+)" class="show-card".+?<img src="([^"]+)".+?<p class="title">([^<]+)'
PATCHED_SHOWSERIES_PATTERN = PATCHED_SHOWMOVIES_PATTERN


def __checkForNextPageM(sHtmlContent, sUrl, oParser):
    aResult = oParser.parse(sHtmlContent,'rel="next".+?href="([^"]+)"')
    if aResult[0]:
        return aResult[1][0]
    return False


def __checkForNextPageS(sHtmlContent, sUrl, oParser):
    aResult = oParser.parse(sHtmlContent,'rel="next".+?href="([^"]+)"')
    if aResult[0]:
        return aResult[1][0]
    return False


def build_search_url(URL_MAIN, text):
    return URL_MAIN + 'search?s=' + quote(text)


def showHosters():
    oGui = cGui()

    iph = cInputParameterHandler()
    sUrl = iph.getValue('siteUrl')
    sMovieTitle = iph.getValue('sMovieTitle')
    sThumb = iph.getValue('sThumb')

    session = requests.Session()

    headers = {
        'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36'
    }

    try:
        html = session.get(sUrl, headers=headers, timeout=20).text
    except Exception as e:
        VSlog('download failed %s' % e)
        return

    m = re.search(r'watchResolveKey\s*=\s*"([^"]+)"', html)

    if not m:
        VSlog('fallback iframe mode')

        iframe_matches = re.findall(
            r'<iframe[^>]+src="([^"]+)"',
            html,
            re.I
        )

        for host_url in iframe_matches:
            oHoster = cHosterGui().checkHoster(host_url)
            if oHoster:
                oHoster.setDisplayName('Iframe')
                oHoster.setFileName(sMovieTitle)
                cHosterGui().showHoster(oGui,oHoster,host_url,sThumb)

        oGui.setEndOfDirectory()
        return

    resolve_key = m.group(1)

    m = re.search(r'csrfToken\s*=\s*"([^"]+)"', html)
    if not m:
        return

    csrf_token = m.group(1)

    servers = re.findall(
        r'"name":"([^"]+)".*?"resolve_token":"([^"]+)"',
        html,
        re.DOTALL
    )

    for server_name, token in servers:

        payload = {
            'key': resolve_key,
            'token': token,
            'human_signal': {
                'version':1,
                'elapsed_ms':2500,
                'visible_ms':2500,
                'pointer':3,
                'click':1,
                'touch':0,
                'scroll':1,
                'key':0
            }
        }

        try:
            r = session.post(
                'https://egy-best.day/watch/resolve',
                json=payload,
                headers={
                    'User-Agent':headers['User-Agent'],
                    'Referer':sUrl,
                    'X-CSRF-TOKEN':csrf_token,
                    'X-Requested-With':'XMLHttpRequest',
                    'Accept':'application/json'
                },
                timeout=20
            )

            data = r.json()

            if not data.get('ok'):
                continue

            host_url = data.get('url')
            if not host_url:
                continue

            oHoster = cHosterGui().checkHoster(host_url)
            if oHoster:
                oHoster.setDisplayName(server_name)
                oHoster.setFileName(sMovieTitle)
                cHosterGui().showHoster(oGui,oHoster,host_url,sThumb)

        except Exception as e:
            VSlog('resolver error %s' % e)

    oGui.setEndOfDirectory()
