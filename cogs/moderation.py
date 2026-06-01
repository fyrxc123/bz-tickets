import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional
import utils.db as db
from utils.helpers import success_embed, error_embed, info_embed

class ModerationCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name='blacklist', description='Blacklist a user from opening tickets')
    @app_commands.describe(user_id='Discord User ID', reason='Reason for blacklist')
    @app_commands.default_permissions(administrator=True)
    async def blacklist(self, interaction: discord.Interaction, user_id: str, reason: str = 'No reason provided'):
        if not user_id.isdigit():
            await interaction.response.send_message(embed=error_embed('Invalid user ID.'), ephemeral=True)
            return

        uid = int(user_id)
        db.add_to_blacklist(interaction.guild.id, uid, reason, interaction.user.id)

        # Log to blacklist channel
        cfg = db.get_guild_config(interaction.guild.id)
        log_ch_id = cfg.get('blacklist_log_channel_id')
        if log_ch_id:
            log_ch = interaction.guild.get_channel(log_ch_id)
            if log_ch:
                e = discord.Embed(title='🚫 User Blacklisted', color=0xED4245)
                e.add_field(name='User', value=f'<@{uid}> (`{uid}`)', inline=True)
                e.add_field(name='Moderator', value=interaction.user.mention, inline=True)
                e.add_field(name='Reason', value=reason, inline=False)
                import datetime
                e.timestamp = datetime.datetime.utcnow()
                await log_ch.send(embed=e)

        await interaction.response.send_message(
            embed=success_embed('User Blacklisted', f'<@{uid}> has been blacklisted.\n**Reason:** {reason}'),
            ephemeral=True
        )

    @app_commands.command(name='unblacklist', description='Remove a user from the ticket blacklist')
    @app_commands.describe(user_id='Discord User ID')
    @app_commands.default_permissions(administrator=True)
    async def unblacklist(self, interaction: discord.Interaction, user_id: str):
        if not user_id.isdigit():
            await interaction.response.send_message(embed=error_embed('Invalid user ID.'), ephemeral=True)
            return
        uid = int(user_id)
        bl = db.is_blacklisted(interaction.guild.id, uid)
        if not bl:
            await interaction.response.send_message(embed=error_embed('User is not blacklisted.'), ephemeral=True)
            return
        db.remove_from_blacklist(interaction.guild.id, uid)

        # Log
        cfg = db.get_guild_config(interaction.guild.id)
        log_ch_id = cfg.get('blacklist_log_channel_id')
        if log_ch_id:
            log_ch = interaction.guild.get_channel(log_ch_id)
            if log_ch:
                e = discord.Embed(title='✅ User Unblacklisted', color=0x57F287)
                e.add_field(name='User', value=f'<@{uid}> (`{uid}`)', inline=True)
                e.add_field(name='Moderator', value=interaction.user.mention, inline=True)
                import datetime
                e.timestamp = datetime.datetime.utcnow()
                await log_ch.send(embed=e)

        await interaction.response.send_message(
            embed=success_embed('User Unblacklisted', f'<@{uid}> has been removed from the blacklist.'),
            ephemeral=True
        )

    @app_commands.command(name='blacklistcheck', description='Check if a user is blacklisted')
    @app_commands.describe(user_id='Discord User ID')
    @app_commands.default_permissions(manage_guild=True)
    async def blacklistcheck(self, interaction: discord.Interaction, user_id: str):
        if not user_id.isdigit():
            await interaction.response.send_message(embed=error_embed('Invalid user ID.'), ephemeral=True)
            return
        uid = int(user_id)
        bl = db.is_blacklisted(interaction.guild.id, uid)
        if bl:
            import datetime
            ts = datetime.datetime.fromtimestamp(bl.get('timestamp', 0)).strftime('%Y-%m-%d %H:%M UTC')
            e = error_embed(f'<@{uid}> is blacklisted')
            e.add_field(name='Reason', value=bl.get('reason', 'N/A'), inline=False)
            e.add_field(name='Blacklisted By', value=f"<@{bl.get('moderator_id','?')}>", inline=True)
            e.add_field(name='Date', value=ts, inline=True)
            await interaction.response.send_message(embed=e, ephemeral=True)
        else:
            await interaction.response.send_message(
                embed=success_embed(f'<@{uid}> is not blacklisted'),
                ephemeral=True
            )


async def setup(bot):
    await bot.add_cog(ModerationCog(bot))
