import discord
from discord.ext import commands
from discord import app_commands
import random
import string
import utils.db as db
from utils.helpers import success_embed, error_embed, info_embed

def generate_save_id() -> str:
    chars = string.ascii_lowercase + string.digits
    return 'bz-' + ''.join(random.choices(chars, k=6))


class SavesCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name='bzsave', description='Save current bot configuration as a snapshot')
    @app_commands.default_permissions(administrator=True)
    async def bzsave(self, interaction: discord.Interaction):
        cfg = db.get_guild_config(interaction.guild.id)
        types = db.get_ticket_types(interaction.guild.id)
        save_data = {
            'guild_id': interaction.guild.id,
            'guild_name': interaction.guild.name,
            'config': cfg,
            'ticket_types': types,
            'saved_by': interaction.user.id,
            'saved_at': __import__('time').time()
        }
        save_id = generate_save_id()
        db.create_save(save_id, save_data)

        e = success_embed(
            'Config Saved!',
            f'Your configuration has been saved.\n\n'
            f'**Save ID:** `{save_id}`\n\n'
            f'Use `/bzload {save_id}` to restore this config.'
        )
        await interaction.response.send_message(embed=e, ephemeral=True)

    @app_commands.command(name='bzload', description='Load a saved configuration snapshot')
    @app_commands.describe(save_id='Save ID from /bzsave (e.g. bz-043f15)')
    @app_commands.default_permissions(administrator=True)
    async def bzload(self, interaction: discord.Interaction, save_id: str):
        save = db.load_save(save_id.strip().lower())
        if not save:
            await interaction.response.send_message(
                embed=error_embed('Save not found', f'No save with ID `{save_id}` exists.'),
                ephemeral=True
            )
            return

        cfg = save.get('config', {})
        types = save.get('ticket_types', [])
        db.set_guild_config(interaction.guild.id, cfg)
        db.set_ticket_types(interaction.guild.id, types)

        import datetime
        saved_at = datetime.datetime.fromtimestamp(save.get('saved_at', 0)).strftime('%Y-%m-%d %H:%M UTC')
        e = success_embed(
            'Config Loaded!',
            f'Configuration from `{save_id}` has been restored.\n\n'
            f'**Originally from:** {save.get("guild_name","Unknown")}\n'
            f'**Saved:** {saved_at}\n'
            f'**Ticket Types:** {len(types)}'
        )
        await interaction.response.send_message(embed=e, ephemeral=True)


async def setup(bot):
    await bot.add_cog(SavesCog(bot))
