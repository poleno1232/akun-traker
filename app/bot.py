import discord
from discord.ext import commands
import requests
import psycopg
import validators

from systatus import Systatus
from backupper import BackupNotifier
from backups import backup_starter
from tracker import Tracker
from db import DB
import re
from fusion_brain import Text2ImageAPI
from helpers import *
from roller import Roller
from babyposter import Babyposter
import exceptions


if __name__ == "__main__":
    bot_logger = logger_maker()
    queue = initialize_redis()
    config = Config()
    config.initConfig(True)

    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix="!!", intents=intents)

    pic_generator = Text2ImageAPI(
        config.get('fusion_brain_api_url'),
        config.get('fusion_brain_api_key'),
        config.get('fusion_brain_secret'),
        queue
    )

    # babyposting = Babyposter(queue)
    # backup_posting = BackupNotifier(queue)
    # systatus = Systatus(config, bot)

    roll_obj = Roller()

    db = DB(config)


    async def addQuest(url: str):
        global db
        global config

        url = config.get('akun_api_url') + url

        response = requests.get(url)

        if response.ok:
            content = response.json()
            name = re.sub('[^a-zA-Z0-9]+', '-', content['t'])
            await db.insert('tracked_quests', {'url': url, 'name': name})
            bot_logger.info("New quest added: " + content['t'])
        else:
            bot_logger.critical(
                "Unsuccessful response detected. Code: " + str(response.status_code) + ". Reason: " + response.reason
            )


    @bot.event
    async def on_ready():
        global config, pic_generator, babyposting, backup_posting, queue
        await bot.add_cog(Tracker(bot, db, config, queue, "quests"))
        await bot.add_cog(pic_generator)
        # pic_generator.start_bot(bot)
        # babyposting.start_bot(bot)
        # backup_posting.start_bot(bot)
        # systatus.start_bot()
        channel = await bot.fetch_channel(int(config.get('announcement_channel')))
        bot_logger.info("Bot started")

        await channel.send("Bot is functional. Please type !!help to get additional info")

    @bot.command(brief="Add new quest to tracker")
    @commands.has_role(config.get('plagg'))
    async def add_quest(ctx, arg):
        global config

        try:
            validators.url(config.get('akun_api_url') + arg)
            await addQuest(arg)
            await ctx.send("Updated")
        except validators.ValidationError:
            await ctx.send("Url is not valid.")
        except psycopg.Error as err:
            await ctx.send(f"Unexpected {err=}, {type(err)}")


    @bot.command(brief="Generate art, using Fusion Brain Kadinsky 3.0.",
                 description="Use \" quotation to write your prompt.")
    async def generate(ctx: discord.ext.commands.Context, prompt, style: str = 'DEFAULT', negative_prompt: str = None):
        global pic_generator
        pic_generator.get_model()
        uuid = pic_generator.generate(prompt, pic_generator.get_model(), negative_prompt, style)
        await ctx.send('Art generation started.')
        pic_generator.queue.set(uuid, str(ctx.channel.id), pic_generator.queue_name)
        pic_generator.genDict[uuid] = ctx


    @bot.command(brief="Show available styles.", description="Show as \"Title: Name-for-gen\"")
    async def styles(ctx: discord.ext.commands.Context):
        global pic_generator

        await ctx.send(pic_generator.styles())


    @bot.command()
    async def segs(ctx):
        with open('segs.jpg', 'rb') as f:
            picture = discord.File(f)
            await ctx.send(file=picture)


    @bot.command(brief="Shows list of scheduled and live quests")
    async def active(ctx):
        global db, config

        rows = await db.all('tracked_quests')
        msg = ""

        for row in rows:
            if not isinstance(row[6], str) and not row[3]:
                continue

            msg += makeQuestString(row, config)

        await ctx.send(msg)


    @bot.command(brief="Show list of all tracked quests")
    async def quests(ctx):
        global db
        global config

        rows = await db.all('tracked_quests')
        msg = ""

        for row in rows:
            msg += makeQuestString(row, config)

        await ctx.send(msg)

    @bot.command(brief="Roll a dice, similar to Akun dice")
    async def dice(ctx, *, arg):
        string = roll_obj.decipher_string(arg)
        result = "Result: ```\n" + string + "```"
        await ctx.send(result)


    # @bot.command(brief="Get server status")
    # async def status(ctx):
    #     result = await systatus.request_status()
    #     await ctx.send(result)

    # @bot.command(brief="You know the rules, and so do I.")
    # @commands.has_role(config.get('tormentor'))
    # async def say_goodbye(ctx):
    #     for baby in range(randint(5, 7)):
    #         picture = discord.File('babies.webp', 'baby.webp')
    #         await ctx.send(file=picture)
    #         time.sleep(2)

    # @bot.command(brief="You know the rules, and so do I.")
    # @commands.has_role(config.get('plagg'))
    # async def set_babies(ctx: discord.ext.commands.Context, arg):
    #     global babyposting
    #
    #     try:
    #         await babyposting.babytrack(arg, ctx)
    #     except exceptions.NonNumericException:
    #         await ctx.send("Wrong minutes value")
    #         return
    #
    #     await ctx.send("Timer set")

    # @bot.command(brief="Backups quest. You must supply a special URL, equal to this: https://fiction.live/api/node/8FMBQjnRek5BEt8dw")
    # async def backup(ctx: discord.ext.commands.Context, arg: str):
    #     global queue
    #
    #     await backup_starter.prepare_for_backup(queue, 'backup', arg, ctx)

    bot.run(config.get('bot_token'))
