import logging

import discord
from discord import app_commands
from discord.ext import commands, tasks

from utils import outcome, parse_local_datetime, parse_score, record_line

log = logging.getLogger(__name__)

YES = "✅"
NO = "❌"


class Scrims(commands.Cog):
    """Schedule scrims, remind the players who are coming, and keep a record of results."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config = bot.config
        self.db = bot.db
        self.reminder_loop.start()

    def cog_unload(self):
        self.reminder_loop.cancel()

    @app_commands.command(name="scrim", description="Announce a scrim and let players confirm if they're coming")
    @app_commands.describe(
        opponent="Team you're playing against",
        date="Date, like 2026-12-24 or 24/12",
        time="Start time, like 19:30",
        notes="Optional extra info (format, lobby, server...)",
    )
    async def scrim(self, interaction: discord.Interaction, opponent: str, date: str, time: str, notes: str | None = None):
        try:
            starts_at = parse_local_datetime(date, time, self.config.timezone)
        except ValueError as error:
            await interaction.response.send_message(str(error), ephemeral=True)
            return
        if starts_at <= discord.utils.utcnow():
            await interaction.response.send_message("That time has already passed.", ephemeral=True)
            return

        scrim_id = self.db.add_scrim(interaction.channel_id, opponent, starts_at)
        embed = discord.Embed(title=f"Scrim vs {opponent}", color=discord.Color.blurple())
        embed.add_field(
            name="When", value=f"{discord.utils.format_dt(starts_at, 'F')} ({discord.utils.format_dt(starts_at, 'R')})"
        )
        if notes:
            embed.add_field(name="Notes", value=notes, inline=False)
        embed.set_footer(text=f"React {YES} if you can play or {NO} if you can't · Posted by {interaction.user.display_name}")

        await interaction.response.send_message(embed=embed)
        message = await interaction.original_response()
        self.db.set_scrim_message(scrim_id, message.id)
        await message.add_reaction(YES)
        await message.add_reaction(NO)

    @app_commands.command(name="upcoming", description="List the next scheduled scrims")
    async def upcoming(self, interaction: discord.Interaction):
        scrims = self.db.upcoming_scrims(discord.utils.utcnow())
        if not scrims:
            await interaction.response.send_message("No scrims scheduled. Use /scrim to add one.", ephemeral=True)
            return
        lines = [
            f"**{s.opponent}** · {discord.utils.format_dt(s.starts_at, 'f')} ({discord.utils.format_dt(s.starts_at, 'R')})"
            for s in scrims
        ]
        embed = discord.Embed(title="Upcoming scrims", description="\n".join(lines), color=discord.Color.blurple())
        await interaction.response.send_message(embed=embed)

    @tasks.loop(minutes=1)
    async def reminder_loop(self):
        for scrim in self.db.scrims_to_remind(discord.utils.utcnow(), self.config.reminder_minutes):
            self.db.mark_reminded(scrim.id)
            channel = self.bot.get_channel(scrim.channel_id)
            if channel is None:
                continue
            players = await self._confirmed_players(channel, scrim.message_id)
            mentions = " ".join(player.mention for player in players) or "Nobody confirmed yet!"
            try:
                await channel.send(
                    f"⏰ Scrim vs **{scrim.opponent}** starts {discord.utils.format_dt(scrim.starts_at, 'R')}. {mentions}"
                )
            except discord.HTTPException:
                log.exception("Could not send reminder for scrim %s", scrim.id)

    async def _confirmed_players(self, channel, message_id: int | None) -> list[discord.abc.User]:
        if message_id is None:
            return []
        try:
            message = await channel.fetch_message(message_id)
        except discord.HTTPException:
            return []
        for reaction in message.reactions:
            if str(reaction.emoji) == YES:
                return [user async for user in reaction.users() if not user.bot]
        return []

    @reminder_loop.before_loop
    async def before_reminder_loop(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="result", description="Save the result of a scrim")
    @app_commands.describe(opponent="Team you played against", score="Your score first, like 2-1")
    async def result(self, interaction: discord.Interaction, opponent: str, score: str):
        try:
            ours, theirs = parse_score(score)
        except ValueError as error:
            await interaction.response.send_message(str(error), ephemeral=True)
            return
        self.db.add_result(opponent, ours, theirs, discord.utils.utcnow())
        emoji = {"W": "🏆", "L": "💀", "D": "🤝"}[outcome(ours, theirs)]
        record = record_line([(r.our_score, r.their_score) for r in self.db.results(opponent)])
        await interaction.response.send_message(
            f"{emoji} Saved: **{ours}-{theirs}** vs **{opponent}**. Record against them: {record}"
        )

    @app_commands.command(name="history", description="Show scrim results, overall or against one team")
    @app_commands.describe(opponent="Optional: only show results against this team")
    async def history(self, interaction: discord.Interaction, opponent: str | None = None):
        results = self.db.results(opponent)
        if not results:
            await interaction.response.send_message("No results saved yet. Use /result after a scrim.", ephemeral=True)
            return

        scores = [(r.our_score, r.their_score) for r in results]
        title = f"History vs {results[0].opponent}" if opponent else "Scrim history"
        embed = discord.Embed(title=title, description=f"Record: **{record_line(scores)}**", color=discord.Color.gold())

        if opponent:
            recent = "\n".join(
                f"`{outcome(r.our_score, r.their_score)}` {r.our_score}-{r.their_score}"
                f" · {discord.utils.format_dt(r.played_at, 'd')}"
                for r in results[:10]
            )
            embed.add_field(name="Last games", value=recent, inline=False)
        else:
            by_team: dict[str, list[tuple[int, int]]] = {}
            names: dict[str, str] = {}
            for r in results:
                key = r.opponent.casefold()
                names.setdefault(key, r.opponent)
                by_team.setdefault(key, []).append((r.our_score, r.their_score))
            ranked = sorted(by_team.items(), key=lambda item: len(item[1]), reverse=True)[:15]
            embed.add_field(
                name="By team",
                value="\n".join(f"**{names[key]}** · {record_line(s)}" for key, s in ranked),
                inline=False,
            )
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Scrims(bot))
