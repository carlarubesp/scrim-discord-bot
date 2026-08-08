import discord
from discord.ext import commands, tasks
import logging
from dotenv import load_dotenv
import os
import datetime

load_dotenv()
token = os.getenv('DISCORD_TOKEN')
channel_origin_id = int(os.getenv('CHANNEL_ORIGIN_ID'))
channel_destination_id = int(os.getenv('CHANNEL_DESTINATION_ID'))

handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')

# Change intents on the page if necessary
intents = discord.Intents.default()
intents.message_content=True

# Calls the bot using '!'
bot = commands.Bot(command_prefix='!', intents=intents)

# Sends messages from one channel to another every 3 days by reading the history (loops every hour)
@tasks.loop(hours = 24)
async def archive_scrims():
    todays_scrims = bot.get_channel(channel_origin_id)
    archive_scrims = bot.get_channel(channel_destination_id)

    # If channel does not exist, return
    if not todays_scrims or not archive_scrims:
        return

    limit_date = discord.utils.utcnow() - datetime.timedelta(days = 3)

    async for message in todays_scrims.history():
        # If the author of the message is the user, ignore it
        if message.author == bot.user:
                return

        # If the message is 3 days old, then send a new message to the other channel with all the attachments and content
        if message.created_at < limit_date:
            try:
                attachments = [await attachment.to_file() for attachment in message.attachments]
                await archive_scrims.send(content=message.content, files=attachments)
                await message.delete()
            except Exception as e:
                print(f"Sending the message failed because of: {e}")

# Event that triggers when the bot is initialized
@bot.event
async def on_ready():
    print("We are ready to go in")

    if not archive_scrims.is_running():
        archive_scrims.start()

# Runs the bot
bot.run(token, log_handler=handler, log_level=logging.DEBUG)