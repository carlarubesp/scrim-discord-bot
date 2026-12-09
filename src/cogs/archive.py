import datetime
import logging

import discord
from discord import app_commands
from discord.ext import commands, tasks

log = logging.getLogger(__name__)


class Archive(commands.Cog):
    """Moves scrim posts older than N days from the origin channel to the archive channel."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config = bot.config
        self.archive_loop.start()

    def cog_unload(self):
        self.archive_loop.cancel()

    async def archive_old_messages(self) -> int:
        origin = self.bot.get_channel(self.config.channel_origin_id)
        destination = self.bot.get_channel(self.config.channel_destination_id)
        if origin is None or destination is None:
            log.warning("Origin or destination channel not found, check the IDs in .env")
            return 0

        limit_date = discord.utils.utcnow() - datetime.timedelta(days=self.config.archive_after_days)
        moved = 0
        async for message in origin.history(limit=None, before=limit_date, oldest_first=True):
            if message.type not in (discord.MessageType.default, discord.MessageType.reply):
                continue
            try:
                await destination.send(
                    embeds=[self._header(message), *message.embeds][:10],
                    files=[await attachment.to_file() for attachment in message.attachments],
                )
                await message.delete()
                moved += 1
            except discord.HTTPException:
                log.exception("Could not archive message %s", message.id)
        if moved:
            log.info("Archived %d messages", moved)
        return moved

    @staticmethod
    def _header(message: discord.Message) -> discord.Embed:
        """Embed that keeps who posted the message and when, since the copy is sent by the bot."""
        embed = discord.Embed(
            description=message.content or None,
            timestamp=message.created_at,
            color=discord.Color.dark_grey(),
        )
        embed.set_author(name=message.author.display_name, icon_url=message.author.display_avatar.url)
        return embed

    @tasks.loop(hours=24)
    async def archive_loop(self):
        await self.archive_old_messages()

    @archive_loop.before_loop
    async def before_archive_loop(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="archive", description="Archive old scrim posts right now")
    @app_commands.default_permissions(manage_messages=True)
    async def archive_now(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        moved = await self.archive_old_messages()
        await interaction.followup.send(f"Archived {moved} message(s).", ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Archive(bot))
