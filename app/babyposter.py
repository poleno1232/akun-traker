import json
import time
from discord.ext import tasks, commands
import discord
from queue_handler import Redis
import logging
import random, string
import exceptions
import datetime
from random import randint


class Babyposter(commands.Cog):
    def __init__(self, queue: Redis):
        self.queue = queue
        self.logger = logging.getLogger(__name__)
        self.queue_name = "baby"

    def start_bot(self, bot: commands.Bot):
        self.bot = bot
        self.tracker.start()

    @tasks.loop(minutes=1.0)
    async def tracker(self):
        finished_keys = list()
        for key in self.queue.scan_iter():
            job = json.loads(await self.queue.get(key))

            if job['queue'] != self.queue_name:
                continue
            print(job)
            timer = datetime.datetime.fromisoformat(job['data']['eta']).timestamp()

            if timer <= datetime.datetime.now().timestamp():
                await self.post(job['data']['channel'])
                finished_keys.append(key)

        for item in finished_keys:
            self.queue.unset(item)

    async def post(self, channel: str):
        channel = await self.bot.fetch_channel(int(channel))
        await channel.send("Timer is up! Babies incoming!")
        for baby in range(randint(5, 7)):
            time.sleep(2)
            picture = discord.File('babies.webp', 'baby.webp')
            await channel.send(file=picture)

    async def babytrack(self, minutes: str, ctx: discord.ext.commands.Context):
        if not minutes.isnumeric():
            raise exceptions.NonNumericException()

        self.queue.set(
            ''.join(random.choice(string.ascii_uppercase) for i in range(12)),
            {
                'eta': str(datetime.datetime.now() + datetime.timedelta(minutes=int(minutes))),
                'channel': ctx.channel.id
            },
            self.queue_name
        )
