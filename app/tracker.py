import logging

from discord.ext import tasks, commands
from config import Config
import re
import requests
from db import DB
from time import time


class Tracker(commands.Cog):
    def __init__(self, bot: commands.Bot, db: DB, config: Config) -> None:
        self.bot = bot
        self.config = config
        self.db = db
        self.logger = logging.getLogger(__name__)

        print("Tracker loop started")
        self.track.start()
        pass

    async def handleRequestError(self, channel, response: requests.Response):
        code = response.status_code
        reason = response.reason

        await channel.send(
            "Bot encountered an error during sending request to Kas API. Code " + str(code) + ", Reason: " + reason)

    @tasks.loop(minutes=30.0)
    async def track(self):
        result = self.db.all('tracked_quests')
        print("Track cycle started. Fetched: " + str(len(result)))
        start = time()

        for row in result:
            try:
                await self.processRow(row)
            except Exception as e:
                self.logger.exception(e)
                e.add_note("Error occurred on " + row[1])

        print("Track cycle complete. Execution time: " + str(round(time() - start, 5)) + " seconds")

    async def processRow(self, row):
        print("Row: " + ', '.join(map(str, row)))
        url = row[1]

        response = requests.get(url)
        channel = await self.bot.fetch_channel(int(self.config.get('announcement_channel')))

        if response.ok:
            content = response.json()

            if 'isLive' not in content:
                content['isLive'] = False

            name = re.sub('[^a-zA-Z]+', '-', content['t'])
            liveCheck = content['isLive'] is not False and row[3] is False

            if liveCheck:
                await channel.send(
                    "Quest **" + content['t'] + "** is live! Link:\n" + self.config.get('akun_main_url') + name + '/' +
                    content['_id'])

            changes = await self.processNewUpdateRequest(row, content)

            if len(changes) > 0:
                if 'next_live' in changes:
                    await channel.send(
                        "Quest **" + content['t'] + "** scheduled next live! Link to quest:\n" + self.config.get(
                            'akun_main_url') + name + '/' + content['_id'])
                if 'last_chapter' in changes:
                    await channel.send(
                        "Quest **" + content['t'] + "** received new chapter! Link to quest:\n" + self.config.get(
                            'akun_main_url') + name + '/' + content['_id'])
                if 'last_update' in changes:
                    await channel.send(
                        "Quest **" + content['t'] + "** received new update! Link to quest:\n" + self.config.get(
                            'akun_main_url') + name + '/' + content['_id'])
                self.db.update('tracked_quests', row[0], changes)
        else:
            await self.handleRequestError(channel, response)

    async def processNewUpdateRequest(self, original, fresh: dict) -> dict:
        lastChapter = list()
        changes = dict()

        for chapter in fresh['bm']:
            if chapter['title'].startswith('#special'):
                break
            lastChapter = chapter

        # Crutch named after Ormos
        if not lastChapter:
            self.logger.warning("No chapter warning. Contact " + fresh['u']['n'] + " to verify")
            return changes

        if original[5] is None or int(original[5]) != int(lastChapter['ct']):
            changes['last_chapter'] = int(lastChapter['ct'])
        if original[3] != fresh['isLive']:
            changes['is_live'] = fresh['isLive']

        name = re.sub('[^a-zA-Z]+', '-', fresh['t'])

        if original[2] != name:
            changes['name'] = name

        if 'nextLive' in fresh and fresh['nextLive'] != False and fresh['nextLive'] != None and (
                not isinstance(original[6], str) or round(int(fresh['nextLive']) / 1000) != int(original[6])):
            changes['next_live'] = str(round(int(fresh['nextLive']) / 1000))

        if 'last_chapter' not in changes:
            response = requests.get(
                self.config.get('chapter_akun_url') + fresh['_id'] + "/" + original[5] + "/9999999999999998")

            if response.ok:
                content = response.json()
                lastUpdate = content[-1]

                if original[4] is None or lastUpdate['_id'] != original[4]:
                    changes['last_update'] = lastUpdate['_id']
            else:
                channel = await self.bot.fetch_channel(int(self.config.get('announcement_channel')))
                await self.handleRequestError(channel, response)

        return changes
