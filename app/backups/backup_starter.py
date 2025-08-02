import random, string
from discord.ext import tasks, commands
import discord
try:
    from app.queue_handler import Redis
except:
    from queue_handler import Redis

async def prepare_for_backup(queue: Redis, queue_name: str, url, ctx: discord.ext.commands.Context):
    story_id = url.split('/')[-1]
    queue.set(
        ''.join(random.choice(string.ascii_uppercase) for i in range(12)),
        {
            'url': url,
            'story_id': story_id,
            'channel': ctx.channel.id
        },
        queue_name
    )

    await ctx.send('Backup put in the queue')