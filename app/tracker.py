import json
import logging

from discord.ext import tasks, commands

from queue_handler import Redis
from config import Config
import requests
from db import DB


class Tracker(commands.Cog):
    def __init__(self, bot: commands.Bot, db: DB, config: Config, queue: Redis, queue_name) -> None:
        self.bot = bot
        self.config = config
        self.db = db
        self.logger = logging.getLogger(__name__)
        self.queue = queue
        self.queue_name = queue_name

        print("Tracker loop started")
        self.track.start()
        pass

    async def handleRequestError(self, channel, response: requests.Response):
        code = response.status_code
        reason = response.reason

        await channel.send(
            "Bot encountered an error during sending request to Kas API. Code " + str(code) + ", Reason: " + reason
        )

    @tasks.loop(seconds=10.0)
    async def track(self):
        finishedKeys = list()
        for key in self.queue.scan_iter():
            job = json.loads(await self.queue.get(key))

            if job['queue'] != self.queue_name:
                continue

            message = job['data']['message']
            channel = await self.bot.fetch_channel(int(self.config.get('announcement_channel')))

            await channel.send(message)
            finishedKeys.append(key)

        for item in finishedKeys:
            self.queue.unset(item)
