# -*- coding: utf-8 -*-
# https://github.com/Kodi-vStream/venom-xbmc-addons
# RADMatrix: the sites list is downloaded from the URL in the setting
# "sites_update_url" (by default the sites.json in the RADMatrix GitHub repo).


from resources.lib.comaddon import addon, siteManager, VSlog
from resources.lib.handler.requestHandler import cRequestHandler
import datetime, time

class cUpdate:


    def getUpdateSetting(self, force=False):
        """Download the online sites list when it is due (or now if force=True).
        Returns True if the list was updated, False if it could not be (no URL set or
        download failed), None if it was not due yet."""
        addons = addon()

        # Empty URL = only the sites.json shipped inside the addon is used.
        sUrl = addons.getSetting('sites_update_url').strip()
        if not sUrl:
            return False

        # Si pas d'ancienne date = premiere installation, on force une vieille date
        setting_time = addons.getSetting('setting_time')
        if not setting_time:
            setting_time = '2000-09-23 10:59:50.877000'

        # delai mise a jour
        time_now = datetime.datetime.now()
        time_service = self.__strptime(setting_time)
        try:
            pluginsupdateduration = int(addons.getSetting('pluginsupdateduration'))
        except ValueError:
            pluginsupdateduration = 4
        time_sleep = datetime.timedelta(hours = pluginsupdateduration)
        if not force and time_now - time_service <= time_sleep:
            return None

        oRequestHandler = cRequestHandler(sUrl)
        try:
            properties = oRequestHandler.request(jsonDecode=True)
        except Exception as e:
            VSlog('RADMatrix sites update failed: %s' % e)
            return False
        # only accept a real site list, never wipe the local one with an error page
        if not isinstance(properties, dict) or not isinstance(properties.get('sites'), dict):
            VSlog('RADMatrix sites update: no valid list at %s' % sUrl)
            return False

        sitesManager = siteManager()
        self.__syncUserChoices(sitesManager, properties)
        sitesManager.setDefaultProps(properties)
        addons.setSetting('setting_time', str(time_now))
        VSlog('RADMatrix sites list updated from %s (%d sources)' % (sUrl, len(properties['sites'])))
        return True


    # When the online list switches a source on or off, apply that change to the
    # user's own on/off copy too; sources whose state did not change keep the
    # user's choice.
    def __syncUserChoices(self, sitesManager, newProps):
        try:
            old = {}
            for sourceName in newProps['sites']:
                old[sourceName] = sitesManager.getDefaultProperty(sourceName, 'active')
            changed = False
            userSites = sitesManager.data.get('sites', {})
            for sourceName, props in newProps['sites'].items():
                newActive = props.get('active')
                if sourceName in userSites and old.get(sourceName) != newActive:
                    userSites[sourceName]['active'] = str(newActive)
                    changed = True
            if changed:
                sitesManager.save()
        except Exception as e:
            VSlog('RADMatrix sites update: could not sync on/off choices: %s' % e)


    # formattage date (bug python)
    def __strptime(self, date):
        if len(date) > 19:
            format = '%Y-%m-%d %H:%M:%S.%f'
        else:
            format = '%Y-%m-%d %H:%M:%S'
        try:
            date = datetime.datetime.strptime(date, format)
        except TypeError:
            date = datetime.datetime(*(time.strptime(date, format)[0:6]))
        return date
