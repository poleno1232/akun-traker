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

        print("Tracker loop started")
        self.track.start()
        pass

    @tasks.loop(minutes=1.0)
    async def track(self):
        result = self.db.all('tracked_quests')
        print("Track cycle started. Fetched: " + str(len(result)))
        start = time()

        for row in result:
            await self.processRow(row)
        
        print("Track cycle complete. Execution time: " + str(round(time() - start, 5)) + " seconds")
    
    async def processRow(self, row):
        print("Row: " + ', '.join(map(str, row)))
        url = row[1]
    
        response = requests.get(url)
        channel = await self.bot.fetch_channel(int(self.config.get('announcement_channel')))

        if response.ok:
            content = response.json()
            name = re.sub('[^a-zA-Z]+', '-', content['t'])
            liveCheck = content['isLive'] is not False and row[3] is False

            if liveCheck:
                await channel.send("Quest **" + content['t'] + "** is live! Link:\n" + self.config.get('akun_main_url') + name + '/' + content['_id'])

            if 'ra' in content['lr']:
                self.db.update('tracked_quests', row[0], {'is_live': content['isLive'], 'name': name, 'last_update': content['lr']['ra']['_id']})
                # await self.checkNewUpdate(row, content, name, channel)
            else:
                self.db.update('tracked_quests', row[0], {'is_live': content['isLive'], 'name': name})
        else:
            response.raise_for_status()
    
    async def checkNewUpdate(self, row, content, name, channel):
        if 'ra' not in content['lr']:
            return
        if 'b' not in content['lr']['ra']:
            if '_id' not in content['lr']['ra']:
                return
        if content['lr']['ra']['b'] != "":
            return
        if row[4] != content['lr']['ra']['_id']:
            await channel.send("Quest **" + content['t'] + "** received update! Link to quest:\n" + self.config.get('akun_main_url') + name + '/' + content['_id'])