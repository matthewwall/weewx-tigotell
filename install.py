# installer for the weewx-tigotell driver
# Copyright 2026 Matthew Wall
# Distributed under the terms of the GNU Public License (GPLv3)

from io import StringIO
import configobj
from weecfg.extension import ExtensionInstaller

TIGOTELL_DEFAULTS = u"""
[TigoTell]
    driver = user.tigotell

    # the hostname or ip address of the TigoTell server
    server = 192.168.4.1

[DataBindings]
    [[tigo_binding]]
        database = tigo_sqlite
        table_name = archive
        manager = weewx.manager.DaySummaryManager
        schema = user.tigo.schema

[Databases]
    [[tigo_sqlite]]
        database_name = tigo.sdb
        database_type = SQLite
"""

defaults_dict = configobj.ConfigObj(StringIO(TIGO_DEFAULTS), encoding='utf-8')

def loader():
    return TigoTellInstaller()

class TigoTellInstaller(ExtensionInstaller):
    def __init__(self):
        super(TigoTellInstaller, self).__init__(
            version="0.1",
            name='tigo',
            description='Capture data from Tigo optimizers using TigoTell',
            author="Matthew Wall",
            author_email="mwall@users.sourceforge.net",
            config=defaults_dict,
            files=[('bin/user', ['bin/user/tigotell.py'])]
            )

    def configure(self, engine):
        engine.config_dict['Station']['station_type'] = 'TigoTell'
        engine.config_dict['StdArchive']['data_binding'] = 'tigo_binding'
