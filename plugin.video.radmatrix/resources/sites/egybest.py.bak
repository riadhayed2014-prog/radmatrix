# -*- coding: utf-8 -*-
#############################################################
# Yonn1981 https://github.com/Yonn1981/Repo
# Rewritten for current egybeest.com structure
#############################################################

import requests, re
from urllib.parse import quote

from resources.lib.gui.hoster import cHosterGui
from resources.lib.gui.gui import cGui
from resources.lib.handler.inputParameterHandler import cInputParameterHandler
from resources.lib.handler.outputParameterHandler import cOutputParameterHandler
from resources.lib.handler.requestHandler import cRequestHandler
from resources.lib.parser import cParser
from resources.lib.comaddon import VSlog, siteManager, addon

ADDON = addon()
icons = ADDON.getSetting('defaultIcons')

SITE_IDENTIFIER = 'egybest'
SITE_NAME = 'EgyBest'
SITE_DESC = 'arabic vod'

URL_MAIN = siteManager().getUrlMain(SITE_IDENTIFIER)
if not URL_MAIN or 'egybeest' not in URL_MAIN:
    URL_MAIN = 'https://egybeest.com/'
if not URL_MAIN.endswith('/'):
    URL_MAIN += '/'

# ------------------------------------------------------------------
# Category URLs (confirmed live)
# ------------------------------------------------------------------
RAMADAN_SERIES = (URL_MAIN + 'category/مسلسلات-رمضان-2026', 'showSeries')

MOVIE_EN    = (URL_MAIN + 'category/افلام-اجنبي',   'showMovies')
MOVIE_AR    = (URL_MAIN + 'category/افلام-عربي',    'showMovies')
MOVIE_HI    = (URL_MAIN + 'category/افلام-هندي',    'showMovies')
MOVIE_ASIAN = (URL_MAIN + 'category/افلام-اسيوية',  'showMovies')
MOVIE_TURK  = (URL_MAIN + 'category/افلام-تركية',   'showMovies')
KID_MOVIES  = (URL_MAIN + 'category/افلام-انمي',    'showMovies')

SERIE_EN    = (URL_MAIN + 'category/مسلسلات-اجنبي',  'showSeries')
SERIE_TR    = (URL_MAIN + 'category/مسلسلات-تركية',  'showSeries')
SERIE_AR    = (URL_MAIN + 'category/مسلسلات-عربي',   'showSeries')
SERIE_ASIA  = (URL_MAIN + 'category/مسلسلات-اسيوية', 'showSeries')
SERIE_DUB   = (URL_MAIN + 'category/مسلسلات-مدبلجة', 'showSeries')
SERIE_HI    = (URL_MAIN + 'category/مسلسلات-هندية',  'showSeries')

ANIM_NEWS   = (URL_MAIN + 'category/مسلسلات-انمي',   'showSeries')
ANIM_MOVIES = (URL_MAIN + 'category/افلام-انمي',     'showMovies')

TV_SHOWS    = (URL_MAIN + 'category/برامج-تلفزيونية', 'showSeries')
WRESTLING   = (URL_MAIN + 'category/عروض-مصارعة',    'showSeries')

# Search form uses ?s=
URL_SEARCH = (URL_MAIN + '?s=', 'showMovies')
FUNCTION_SEARCH = 'showMovies'

# ------------------------------------------------------------------
# Card regex — handles multi-line <a> tag with class="show-card"
# Group 1: href, Group 2: img src, Group 3: img alt (title)
# ------------------------------------------------------------------
CARD_PATTERN = r'<a\s+href="([^"]+)"\s+class="show-card"[^>]*>\s*<img\s+src="([^"]+)"\s+alt="([^"]+)"'

USER_AGENT = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
              '(KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36 Edg/114.0.1823.58')


# ==================================================================
# Menu
# ==================================================================
def load():
    oGui = cGui()

    oOutputParameterHandler = cOutputParameterHandler()
    oOutputParameterHandler.addParameter('siteUrl', 'http://venom/')
    oGui.addDir(SITE_IDENTIFIER, 'showSearch', 'SEARCH MOVIES', icons + '/Search.png', oOutputParameterHandler)

    oOutputParameterHandler = cOutputParameterHandler()
    oOutputParameterHandler.addParameter('siteUrl', 'http://venom/')
    oGui.addDir(SITE_IDENTIFIER, 'showSearchSeries', 'SEARCH SERIES', icons + '/Search.png', oOutputParameterHandler)

    def _add(url, label, icon, action):
        h = cOutputParameterHandler()
        h.addParameter('siteUrl', url)
        oGui.addDir(SITE_IDENTIFIER, action, label, icons + icon, h)

    _add(MOVIE_EN[0],    'أفلام أجنبية',       '/MoviesEnglish.png', 'showMovies')
    _add(MOVIE_AR[0],    'أفلام عربية',        '/Arabic.png',        'showMovies')
    _add(MOVIE_ASIAN[0], 'أفلام أسيوية',       '/Asian.png',         'showMovies')
    _add(MOVIE_TURK[0],  'أفلام تركية',        '/Turkish.png',       'showMovies')
    _add(MOVIE_HI[0],    'أفلام هندية',        '/Hindi.png',         'showMovies')
    _add(KID_MOVIES[0],  'أفلام كرتون',        '/Cartoon.png',       'showMovies')
    _add(ANIM_MOVIES[0], 'افلام انمي',         '/Anime.png',         'showMovies')

    _add(SERIE_EN[0],   'مسلسلات أجنبية',      '/TVShowsEnglish.png', 'showSeries')
    _add(SERIE_AR[0],   'مسلسلات عربية',       '/Arabic.png',         'showSeries')
    _add(SERIE_ASIA[0], 'مسلسلات أسيوية',      '/Asian.png',          'showSeries')
    _add(SERIE_TR[0],   'مسلسلات تركية',       '/Turkish.png',        'showSeries')
    _add(SERIE_HI[0],   'مسلسلات هندية',       '/Hindi.png',          'showSeries')
    _add(SERIE_DUB[0],  'مسلسلات مدبلجة',      '/Arabic.png',         'showSeries')
    _add(ANIM_NEWS[0],  'مسلسلات إنمي',        '/Anime.png',          'showSeries')
    _add(RAMADAN_SERIES[0], 'مسلسلات رمضان',   '/Ramadan.png',        'showSeries')
    _add(TV_SHOWS[0],   'برامج تلفزيونية',     '/TVShows.png',        'showSeries')
    _add(WRESTLING[0],  'عروض مصارعة',         '/Wrestling.png',      'showSeries')

    oGui.setEndOfDirectory()


# ==================================================================
# Search
# ==================================================================
def showSearch():
    oGui = cGui()
    sSearchText = oGui.showKeyBoard()
    if sSearchText:
        sUrl = URL_SEARCH[0] + sSearchText
        showMovies(sUrl)
        oGui.setEndOfDirectory()
        return


def showSearchSeries():
    oGui = cGui()
    sSearchText = oGui.showKeyBoard()
    if sSearchText:
        sUrl = URL_SEARCH[0] + sSearchText
        showMovies(sUrl)
        oGui.setEndOfDirectory()
        return


# ==================================================================
# Helpers
# ==================================================================
def _cleanTitle(t):
    t = (t.replace("مشاهدة", "")
          .replace("مترجمة", "").replace("مترجم", "")
          .replace("فيلم", "").replace("مسلسل", "")
          .replace("انمي", "").replace("أنمي", "")
          .replace("والأخيرة", "").replace("والاخيرة", "")
          .replace("مدبلج للعربية", "مدبلج")
          .replace("كاملة", "").replace("كامل", "")
          .replace("حلقات كاملة", "")
          .replace("اونلاين", "").replace("اون لاين", "")
          .replace("مباشرة", "").replace("انتاج", "")
          .replace("جودة عالية", "").replace("HD", "")
          .replace("السلسلة الوثائقية", "").replace("الفيلم الوثائقي", "")
          .strip())
    return t


def _nextPage(sHtmlContent):
    """Return the first ?page=N href (the next page link)."""
    oParser = cParser()
    aResult = oParser.parse(sHtmlContent, r'<a[^>]+href="([^"]+\?page=\d+)"')
    if aResult[0]:
        return aResult[1][0]
    return False


def __checkForNextPageM(sHtmlContent, sUrl):
    return _nextPage(sHtmlContent)


def __checkForNextPageS(sHtmlContent, sUrl):
    return _nextPage(sHtmlContent)


# ==================================================================
# Listing (shared by movies and series)
# ==================================================================
def _listFromCategory(sSearch, isSeries):
    oGui = cGui()

    if sSearch:
        sUrl = sSearch
    else:
        oInputParameterHandler = cInputParameterHandler()
        sUrl = oInputParameterHandler.getValue('siteUrl')

    oRequestHandler = cRequestHandler(sUrl)
    sHtmlContent = oRequestHandler.request()

    oParser = cParser()
    aResult = oParser.parse(sHtmlContent, CARD_PATTERN)

    if aResult[0]:
        oOutputParameterHandler = cOutputParameterHandler()
        for aEntry in aResult[1]:
            siteUrl = aEntry[0]
            sThumb  = aEntry[1]
            sTitle  = _cleanTitle(aEntry[2])

            # Both films and series episodes go directly to /film/ or /episode/ pages,
            # so there is no longer a seasons/episodes tree. Jump straight to hosters.
            if sThumb.startswith('//'):
                sThumb = 'https:' + sThumb

            sYear = ''
            m = re.search(r'([0-9]{4})', sTitle)
            if m:
                sYear = m.group(0)
                sTitle = sTitle.replace(sYear, '').strip()

            oOutputParameterHandler.addParameter('siteUrl', siteUrl)
            oOutputParameterHandler.addParameter('sMovieTitle', sTitle)
            oOutputParameterHandler.addParameter('sThumb', sThumb)
            oOutputParameterHandler.addParameter('sYear', sYear)

            oGui.addMovie(SITE_IDENTIFIER, 'showHosters', sTitle, '', sThumb, '', oOutputParameterHandler)

    if not sSearch:
        sNextPage = _nextPage(sHtmlContent)
        if sNextPage:
            oOutputParameterHandler = cOutputParameterHandler()
            oOutputParameterHandler.addParameter('siteUrl', sNextPage)
            oGui.addDir(SITE_IDENTIFIER,
                        'showSeries' if isSeries else 'showMovies',
                        '[COLOR teal]Next >>>[/COLOR]',
                        icons + '/Next.png', oOutputParameterHandler)

    oGui.setEndOfDirectory()


def showMovies(sSearch=''):
    _listFromCategory(sSearch, isSeries=False)


def showSeries(sSearch=''):
    # Series categories now list /episode/ pages directly.
    _listFromCategory(sSearch, isSeries=True)


# Kept as no-op stubs for backward compatibility if any external code references them
def showSeasons():
    showHosters()


def showEpisodes():
    showHosters()


# ==================================================================
# Hoster resolution
# ------------------------------------------------------------------
# Flow:
#   1. GET /film/... or /episode/...      -> extract /watch/... link
#   2. GET /watch/...                     -> extract watchResolveKey,
#                                            resolveUrl, csrfToken,
#                                            data-token list
#   3. POST /watch/resolve (per token)    -> get relative /m/<hash>
#   4. Immediately checkHoster() with full URL
# ==================================================================
def showHosters():
    oGui = cGui()

    oInputParameterHandler = cInputParameterHandler()
    sUrl        = oInputParameterHandler.getValue('siteUrl')
    sMovieTitle = oInputParameterHandler.getValue('sMovieTitle')
    sThumb      = oInputParameterHandler.getValue('sThumb')

    s = requests.Session()
    s.headers.update({'User-Agent': USER_AGENT})

    # ---- 1. Detail page -> /watch/ link ----
    try:
        r1 = s.get(sUrl, timeout=20)
    except Exception as e:
        VSlog('egybest: GET detail failed: %s' % e)
        oGui.setEndOfDirectory()
        return

    watch_match = re.search(r'href="(https://egybeest\.com/watch/[^"]+)"', r1.text)
    if not watch_match:
        VSlog('egybest: no /watch/ link on detail page: %s' % sUrl)
        oGui.setEndOfDirectory()
        return
    watch_url = watch_match.group(1)

    # ---- 2. /watch/ page -> tokens ----
    try:
        r2 = s.get(watch_url, timeout=20)
    except Exception as e:
        VSlog('egybest: GET watch failed: %s' % e)
        oGui.setEndOfDirectory()
        return

    html = r2.text

    try:
        resolve_url = re.search(r'resolveUrl\s*=\s*"([^"]+)"', html).group(1).replace('\\/', '/')
        watch_key   = re.search(r'watchResolveKey\s*=\s*"([^"]+)"', html).group(1)
        csrf_token  = re.search(r'csrfToken\s*=\s*"([^"]+)"', html).group(1)
    except AttributeError:
        VSlog('egybest: could not extract tokens from watch page')
        oGui.setEndOfDirectory()
        return

    tokens = re.findall(r'data-token="([^"]+)"', html)
    if not tokens:
        VSlog('egybest: no data-token buttons found')
        oGui.setEndOfDirectory()
        return

    # Optional: server labels shown next to each button
    server_names = re.findall(r'<span class="fw-bold">([^<]+)</span>', html)

    # Referer must be ASCII -> percent-encode
    referer_safe = quote(watch_url, safe=':/')

    # ---- 3. POST resolve for each server, then immediately show ----
    for i, token in enumerate(tokens):
        try:
            resp = s.post(resolve_url, json={
                'key': watch_key,
                'token': token,
                'human_signal': None,
            }, headers={
                'X-CSRF-TOKEN': csrf_token,
                'X-Requested-With': 'XMLHttpRequest',
                'Accept': 'application/json',
                'Content-Type': 'application/json',
                'Referer': referer_safe,
            }, timeout=20)
            data = resp.json()
        except Exception as e:
            VSlog('egybest: resolve failed for token %s: %s' % (token[:10], e))
            continue

        if not data.get('ok') or not data.get('url'):
            continue

        rel = data['url']
        video_url = rel if rel.startswith('http') else 'https://egybeest.com' + rel

        # Label with server name when available
        sDisplayTitle = sMovieTitle
        if i < len(server_names):
            sDisplayTitle = '%s  [COLOR coral](%s)[/COLOR]' % (sMovieTitle, server_names[i])

        oHoster = cHosterGui().checkHoster(video_url)
        if oHoster:
            oHoster.setDisplayName(sDisplayTitle)
            oHoster.setFileName(sMovieTitle)
            cHosterGui().showHoster(oGui, oHoster, video_url, sThumb)
        else:
            VSlog('egybest: no hoster handler for %s' % video_url)

    oGui.setEndOfDirectory()