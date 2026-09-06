#!/usr/bin/env python
# Copyright 2026 Matthew Wall
# Distributed under the terms of the GNU Public License (GPLv3)
"""
Collect data from Tigo optimizers using TigoTell.
"""

from __future__ import with_statement
import datetime
import os
import time
import urllib
import urllib.error
import urllib.request
import http.client

try:
    import cjson as json
    setattr(json, 'dumps', json.encode)
    setattr(json, 'loads', json.decode)
except (ImportError, AttributeError):
    try:
        import simplejson as json
    except ImportError:
        import json

import weewx.drivers
import weewx.units

import weeutil.logger
import logging
log = logging.getLogger(__name__)
def logdbg(msg):
    log.debug(msg)
def loginf(msg):
    log.info(msg)
def logerr(msg):
    log.error(msg)

# FIXME: gotta figure out how to make logging work for direct invocation
#def logdbg(msg):
#    print(msg)
#def loginf(msg):
#    print(msg)
#def logerr(msg):
#    print(msg)

DRIVER_NAME = 'TigoTell'
DRIVER_VERSION = '0.2'

def loader(config_dict, _):
    return TigoTellDriver(**config_dict[DRIVER_NAME])

def confeditor_loader():
    return TigoTellConfigurationEditor()

# these are fields that we report in each observation cycle.
OBS_FIELDS = [
    'voltage_in',
    'voltage_out',
    'current_in',
    'duty_cycle',
    'temperature',
    'rssi',
]

# each panel has six columns, prefixed with the pv_node_id
MAX_PANELS = 50
schema = [('dateTime', 'INTEGER NOT NULL UNIQUE PRIMARY KEY'),
          ('usUnits', 'INTEGER NOT NULL'),
          ('interval', 'INTEGER NOT NULL')] + \
[('p%s_voltage_in' % (i + 1), 'REAL') for i in range(MAX_PANELS)] + \
[('p%s_voltage_out' % (i + 1), 'REAL') for i in range(MAX_PANELS)] + \
[('p%s_current_in' % (i + 1), 'REAL') for i in range(MAX_PANELS)] + \
[('p%s_duty_cycle' % (i + 1), 'REAL') for i in range(MAX_PANELS)] + \
[('p%s_temperature' % (i + 1), 'REAL') for i in range(MAX_PANELS)] + \
[('p%s_rssi' % (i + 1), 'REAL') for i in range(MAX_PANELS)]

weewx.units.obs_group_dict['voltage_in'] = 'group_volt'
weewx.units.obs_group_dict['voltage_out'] = 'group_volt'
weewx.units.obs_group_dict['current_in'] = 'group_amp'
weewx.units.obs_group_dict['temperature'] = 'group_temperature'


class TigoTellConfigurationEditor(weewx.drivers.AbstractConfEditor):
    @property
    def default_stanza(self):
        return """
[TIGO]
    # The driver to use
    driver = user.tigotell
    # The hostname or ip address of the TigoTell server
    server = REPLACE_ME
"""
    def prompt_for_settings(self):
        print("Specify the hostname or ip address of the TigoTell server")
        tap = self._prompt('server', '192.168.4.1')
        return {'server', server}


class TigoTellDriver(weewx.drivers.AbstractDevice):
    # This driver simply connects to the TigoTell server, downloads JSON
    # status, then parses that into the per-panel parameters.

    def __init__(self, **stn_dict):
        loginf('driver version is %s' % DRIVER_VERSION)
        self.poll_interval = stn_dict.get('poll_interval', 10)
        loginf('poll_interval=%s' % self.poll_interval)
        server = stn_dict.get('server', '192.168.4.1')
        loginf('server=%s' % server)
        self.server_url = "http://%s/json" % server
        loginf('url=%s' % self.server_url)

    def closePort(self):
        pass

    @property
    def hardware_name(self):
        return "TigoTell"

    def genLoopPackets(self):
        while True:
            contents = self.download_json(self.server_url)
            if contents:
                obj = self.parse_json(contents)
                if obj:
                    pkt = self.map_packet(obj)
                    if pkt:
                        yield pkt
            time.sleep(self.poll_interval)

    def download_json(self, server_url):
        try:
            return urllib.request.urlopen(self.server_url).read()
        except (urllib.request.URLError, urllib.error.HTTPError, http.client.IncompleteRead) as e:
            logerr("get data failed: %s" % e)
        return None

    def parse_json(self, line):
        try:
            return json.loads(line)
        except ValueError as e:
            logdbg("parse_json failed: %s" % e)
        return None

    def map_packet(self, obj):
        pkt = dict()
        pkt['dateTime'] = int(time.time() + 0.5)
        pkt['usUnits'] = weewx.METRIC
        for panel in obj['power']:
            label = panel['pv_node_id']
            for field in OBS_FIELDS:
                if field in panel:
                    pkt['p%s_%s' % (label, field)] = float(panel[field])
        pkt['total_frames'] = obj['stats']['total_frames']
        pkt['crc_errors'] = obj['stats']['crc_errors']
        pkt['power_count'] = obj['stats']['power_count']
        pkt['announce_count'] = obj['stats']['announce_count']
        pkt['nodetable_count'] = obj['stats']['nodetable_count']
        pkt['management_count'] = obj['stats']['management_count']
        pkt['uptime_ms'] = obj['uptime_ms']
        return pkt

    
def main():
    import optparse
    from weeutil.weeutil import to_sorted_string

    usage = """%prog [--server=SERVER] [--debug] [--help] [--version]"""

    parser = optparse.OptionParser(usage=usage)
    parser.add_option('--version', action='store_true',
                      help='display driver version')
    parser.add_option('--debug', action='store_true',
                      help='display diagnostic information while running')
    parser.add_option('--server', default="192.168.4.1",
                      help='hostname or ip address of TigoTell server')

    (options, args) = parser.parse_args()

    if options.version:
        print("tigotell driver version %s" % DRIVER_VERSION)
        exit(0)

    if options.debug:
        weewx.debug = 1

    config_dict = {
        'TigoTell': {
            'server': options.server,
        }
    }
    driver = loader(config_dict, None)
    for pkt in driver.genLoopPackets():
        print(to_sorted_string(pkt))

if __name__ == '__main__':
    main()
