import discord
from discord.ext import commands
import requests
import psycopg
import psycopg_binary
import validators
from config import Config
from tracker import Tracker
from db import DB
import re
from random import randint
import time
from fusion_brain import Text2ImageAPI
import datetime
import logging
from logging.handlers import TimedRotatingFileHandler
import json
from queue_handler import Redis
from roller import Roller
from babyposter import Babyposter
import exceptions


def makeQuestString(row):
    id = row[1].split('/')[-1]
    warning = "None\n"

    if row[5] == None:
        warning = " No chapter in the quest. Probably no split made.\n"

    questName = "**Quest:** " + row[2]
    status = "**Status:** " + ("Live" if row[3] else "Offline")
    link = "**Link:** " + config.get('akun_main_url') + row[2] + '/' + id

    nextLive = "Live is not scheduled"

    if isinstance(row[6], str):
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

    babyposting = Babyposter(queue)

    roll_obj = Roller()

    db = DB(config)


    async def addQuest(url: str):
        global db
        global config

        url = config.get('akun_api_url') + url

        response = requests.get(url)

        if response.ok:
            content = response.json()
            name = re.sub('[^a-zA-Z]+', '-', content['t'])
            await db.insert('tracked_quests', {'url': url, 'name': name})
            bot_logger.info("New quest added: " + content['t'])
        else:
            bot_logger.critical(
                "Unsuccessful response detected. Code: " + str(response.status_code) + ". Reason: " + response.reason
            )


    @bot.event
    async def on_ready():
        global config, pic_generator, babyposting
        await bot.add_cog(Tracker(bot, db, config))
        await bot.add_cog(pic_generator)
        pic_generator.start_bot(bot)
        babyposting.start_bot(bot)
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
        global db

        rows = await db.all('tracked_quests')
        msg = ""

        for row in rows:
            if not isinstance(row[6], str) and not row[3]:
                continue

            msg += makeQuestString(row)

        await ctx.send(msg)


    @bot.command(brief="Show list of all tracked quests")
    async def quests(ctx):
        global db
        global config

        rows = await db.all('tracked_quests')
        msg = ""

        for row in rows:
            msg += makeQuestString(row)

        await ctx.send(msg)

    @bot.command(brief="Roll a dice, similar to Akun dice")
    async def dice(ctx, *, arg):
        string = roll_obj.decipher_string(arg)
        result = "Result: ```" + string + "```"
        await ctx.send(result)

    # @bot.command(brief="You know the rules, and so do I.")
    # @commands.has_role(config.get('tormentor'))
    # async def say_goodbye(ctx):
    #     for baby in range(randint(5, 7)):
    #         picture = discord.File('babies.webp', 'baby.webp')
    #         await ctx.send(file=picture)
    #         time.sleep(2)

    @bot.command(brief="You know the rules, and so do I.")
    @commands.has_role(config.get('plagg'))
    async def set_babies(ctx: discord.ext.commands.Context, arg):
        global babyposting

        try:
            await babyposting.babytrack(arg, ctx)
        except exceptions.NonNumericException:
            await ctx.send("Wrong minutes value")
            return

        await ctx.send("Timer set")

    bot.run(config.get('bot_token'))
