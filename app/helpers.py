import time
import datetime
import logging
from logging.handlers import TimedRotatingFileHandler

try:
    from app.queue_handler import Redis
except:
    from queue_handler import Redis

try:
    from app.config import Config
except:
    from config import Config

def makeQuestString(row, config: Config):
    id = row[1].split('/')[-1]
    warning = "None\n"

    if row[5] == None:
        warning = " No chapter in the quest. Probably no split made.\n"

    questName = "**Quest:** " + row[2]
    status = "**Status:** " + ("Live" if row[3] else "Offline")
    link = "**Link:** " + config.get('akun_main_url') + row[2] + '/' + id

    nextLive = "Live is not scheduled"

    if isinstance(row[6], str) and row[6] not in ["None", "False"]:
        nextLiveTimestamp = float(row[6])
        if nextLiveTimestamp > datetime.datetime.now().timestamp():
            nextLiveDate = "**Date of next Live:** " + datetime.datetime.fromtimestamp(nextLiveTimestamp,
                                                                                       datetime.timezone.utc).strftime(
                "%A %d %B of %Y, %H:%M (%I:%M%p) %Z")
            timeToNextLive = "**Next Live in** " + time.strftime("%H:%M", time.gmtime(
                nextLiveTimestamp - datetime.datetime.now().timestamp()))
            nextLive = nextLiveDate + "\n" + timeToNextLive

    warnings = "**Warnings:** " + warning

    return questName + "\n" + status + "\n" + link + "\n" + nextLive + "\n" + warnings + "\n\n"


def logger_maker():
    # format the log entries
    formatter = logging.Formatter('%(asctime)s %(name)s %(levelname)s %(message)s')

    handler = TimedRotatingFileHandler('logs/bot-log.log',
                                       when='midnight',
                                       backupCount=10)
    handler.setFormatter(formatter)
    logger = logging.getLogger(__name__)
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)

    return logger


def initialize_redis():
    redis = Redis()

    return redis