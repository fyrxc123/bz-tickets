import discord
from discord.ext import commands
from discord import app_commands
import utils.db as db
from utils.helpers import info_embed
import datetime

async def update_stats_embed(bot, guild: discord.Guild):
    """Update or create the staff stats embed in the stats channel."""
    cfg = db.get_guild_config(guild.id)
    stats_ch_id = cfg.get('stats_channel_id')
    if not stats_ch_id:
        return
    ch = guild.get_channel(stats_ch_id)
    if not ch:
        return

    stats = db.get_staff_stats(guild.id)
    if not stats:
        return

    sorted_stats = sorted(stats.items(), key=lambda x: x[1], reverse=True)
    lines = []
    medals = ['🥇', '🥈', '🥉']
    for i, (uid, count) in enumerate(sorted_stats):
        medal = medals[i] if i < 3 else f'`#{i+1}`'
        lines.append(f'{medal} <@{uid}> — **{count}** ticket{"s" if count != 1 else ""} closed')

    e = discord.Embed(
        title='📊 Staff Ticket Statistics',
        description='\n'.join(lines) if lines else 'No tickets closed yet.',
        color=0x5865F2
    )
    e.set_footer(text='Updates automatically when a ticket is closed')
    e.timestamp = datetime.datetime.utcnow()

    msg_data = db.get_stats_message_id(guild.id)

    if msg_data and isinstance(msg_data, dict):
        msg_id = msg_data.get('message_id')
        msg_ch_id = msg_data.get('channel_id')
        try:
            msg_ch = guild.get_channel(msg_ch_id) or ch
            msg = await msg_ch.fetch_message(msg_id)
            await msg.edit(embed=e)
            return
        except Exception:
            pass

    # Send new
    msg = await ch.send(embed=e)
    db.set_stats_message_id(guild.id, msg.id, ch.id)


class StatsCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name='bzstats', description='Show staff ticket close statistics')
    @app_commands.default_permissions(manage_guild=True)
    async def bzstats(self, interaction: discord.Interaction):
        stats = db.get_staff_stats(interaction.guild.id)
        if not stats:
            from utils.helpers import error_embed
            await interaction.response.send_message(embed=error_embed('No stats yet.'), ephemeral=True)
            return
        sorted_stats = sorted(stats.items(), key=lambda x: x[1], reverse=True)
        medals = ['🥇', '🥈', '🥉']
        lines = []
        for i, (uid, count) in enumerate(sorted_stats):
            medal = medals[i] if i < 3 else f'`#{i+1}`'
            lines.append(f'{medal} <@{uid}> — **{count}** ticket{"s" if count != 1 else ""} closed')
        e = discord.Embed(title='📊 Staff Ticket Statistics', description='\n'.join(lines), color=0x5865F2)
        e.timestamp = datetime.datetime.utcnow()
        await interaction.response.send_message(embed=e, ephemeral=True)


async def setup(bot):
    await bot.add_cog(StatsCog(bot))
