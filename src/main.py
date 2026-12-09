import logging

import discord
from discord.ext import commands

from config import load_config
from db import Database

EXTENSIONS = ("cogs.archive", "cogs.scrims")


class ScrimBot(commands.Bot):
    def __init__(self, config):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)
        self.config = config
        self.db = Database(config.database_path)

    async def setup_hook(self):
        for extension in EXTENSIONS:
            await self.load_extension(extension)

        # With a GUILD_ID, commands are synced to that server only, which is instant
        if self.config.guild_id:
            guild = discord.Object(id=self.config.guild_id)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
        else:
            await self.tree.sync()

    async def on_ready(self):
        logging.getLogger(__name__).info("Logged in as %s", self.user)
        print(f"We are ready to go in as {self.user}")


def main():
    config = load_config()
    handler = logging.FileHandler(filename="discord.log", encoding="utf-8", mode="w")
    bot = ScrimBot(config)
    bot.run(config.token, log_handler=handler, log_level=logging.INFO, root_logger=True)


if __name__ == "__main__":
    main()
