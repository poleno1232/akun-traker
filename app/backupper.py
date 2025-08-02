import datetime
import json
import logging

from discord.ext import tasks, commands
import discord

from queue_handler import Redis


class BackupNotifier(commands.Cog):
    def __init__(self, queue: Redis):
        self.queue = queue
        self.logger = logging.getLogger(__name__)
        self.queue_name = "backup_finish"

    def start_bot(self, bot: commands.Bot):
        self.bot = bot
        self.tracker.start()

    @tasks.loop(seconds=10.0)
    async def tracker(self):
        finished_keys = list()
        for key in self.queue.scan_iter():
            job = json.loads(await self.queue.get(key))

            if job['queue'] != self.queue_name:
                continue

            channel = await self.bot.fetch_channel(int(job['data']['channel_id']))
            await channel.send(job['data']['msg'])

            finished_keys.append(key)

        for item in finished_keys:
            self.queue.unset(item)