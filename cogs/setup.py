import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional
import utils.db as db
from utils.helpers import success_embed, error_embed, info_embed, is_staff

# ── /bzsetup Modal & Views ────────────────────────────────────────────────────

class TicketTypeModal(discord.ui.Modal, title='Add Ticket Type'):
    t_name = discord.ui.TextInput(label='Type Name', placeholder='e.g. Support', max_length=50)
    t_emoji = discord.ui.TextInput(label='Emoji', placeholder='e.g. 🎫', max_length=10)
    t_description = discord.ui.TextInput(label='Description', placeholder='Short description shown in dropdown', max_length=100)
    t_questions = discord.ui.TextInput(
        label='Questions (one per line)',
        style=discord.TextStyle.paragraph,
        placeholder='What is your issue?\nYour Discord tag?',
        required=False
    )

    def __init__(self, guild_id: int, existing: dict = None):
        super().__init__()
        self.guild_id = guild_id
        if existing:
            self.t_name.default = existing.get('name', '')
            self.t_emoji.default = existing.get('emoji', '')
            self.t_description.default = existing.get('description', '')
            self.t_questions.default = '\n'.join(existing.get('questions', []))

    async def on_submit(self, interaction: discord.Interaction):
        questions = [q.strip() for q in self.t_questions.value.split('\n') if q.strip()]
        types = db.get_ticket_types(self.guild_id)
        new_type = {
            'name': self.t_name.value.strip(),
            'emoji': self.t_emoji.value.strip(),
            'description': self.t_description.value.strip(),
            'questions': questions
        }
        # Replace if same name
        types = [t for t in types if t['name'].lower() != new_type['name'].lower()]
        types.append(new_type)
        db.set_ticket_types(self.guild_id, types)
        await interaction.response.send_message(
            embed=success_embed(f'Ticket type "{new_type["name"]}" saved!'),
            ephemeral=True
        )


class SetupModal(discord.ui.Modal, title='Bandz Ticket Setup'):
    panel_name = discord.ui.TextInput(label='Panel Name', placeholder='Bandz Tickets', default='Bandz Tickets', max_length=80)
    ticket_category = discord.ui.TextInput(label='Ticket Category Name', placeholder='tickets', default='tickets', max_length=50)
    staff_roles = discord.ui.TextInput(label='Staff Role IDs (comma-separated)', placeholder='123456789,987654321', required=False)
    transcript_channel = discord.ui.TextInput(label='Transcript Channel ID', placeholder='Channel ID for transcripts', required=False)
    stats_channel = discord.ui.TextInput(label='Stats Channel ID', placeholder='Channel ID for staff stats embed', required=False)

    async def on_submit(self, interaction: discord.Interaction):
        cfg = db.get_guild_config(interaction.guild.id)
        cfg['panel_name'] = self.panel_name.value.strip()
        cfg['ticket_category'] = self.ticket_category.value.strip()

        staff_ids = []
        for rid in self.staff_roles.value.split(','):
            rid = rid.strip()
            if rid.isdigit():
                staff_ids.append(int(rid))
        cfg['staff_role_ids'] = staff_ids

        if self.transcript_channel.value.strip().isdigit():
            cfg['transcript_channel_id'] = int(self.transcript_channel.value.strip())
        if self.stats_channel.value.strip().isdigit():
            cfg['stats_channel_id'] = int(self.stats_channel.value.strip())

        db.set_guild_config(interaction.guild.id, cfg)
        await interaction.response.send_message(
            embed=success_embed('Setup Complete!', 'Basic config saved. Use `/bzticket` to post your ticket panel.'),
            ephemeral=True
        )


class BlacklistSetupModal(discord.ui.Modal, title='Blacklist Setup'):
    log_channel = discord.ui.TextInput(label='Blacklist Log Channel ID', placeholder='Channel ID', required=True)

    async def on_submit(self, interaction: discord.Interaction):
        if not self.log_channel.value.strip().isdigit():
            await interaction.response.send_message(embed=error_embed('Invalid channel ID'), ephemeral=True)
            return
        db.update_guild_config(interaction.guild.id, 'blacklist_log_channel_id', int(self.log_channel.value.strip()))
        await interaction.response.send_message(embed=success_embed('Blacklist log channel set!'), ephemeral=True)


class WelcomeMessageModal(discord.ui.Modal, title='Welcome Message'):
    message = discord.ui.TextInput(
        label='Welcome Message',
        style=discord.TextStyle.paragraph,
        placeholder='Welcome {user}! A staff member will be with you shortly.',
        default='Welcome {user}! 👋\n\nA staff member will assist you shortly. Please describe your issue in detail.',
        max_length=1000
    )

    async def on_submit(self, interaction: discord.Interaction):
        db.update_guild_config(interaction.guild.id, 'welcome_message', self.message.value)
        await interaction.response.send_message(embed=success_embed('Welcome message saved!'), ephemeral=True)


class MaxTicketsModal(discord.ui.Modal, title='Max Tickets Per User'):
    max_tickets = discord.ui.TextInput(label='Max open tickets per type per user', default='2', max_length=2)

    async def on_submit(self, interaction: discord.Interaction):
        val = self.max_tickets.value.strip()
        if not val.isdigit() or int(val) < 1:
            await interaction.response.send_message(embed=error_embed('Enter a valid number ≥ 1'), ephemeral=True)
            return
        db.update_guild_config(interaction.guild.id, 'max_tickets_per_type', int(val))
        await interaction.response.send_message(embed=success_embed(f'Max tickets per type set to {val}'), ephemeral=True)


class SetupView(discord.ui.View):
    def __init__(self, guild_id: int):
        super().__init__(timeout=300)
        self.guild_id = guild_id

    @discord.ui.button(label='⚙️ Basic Config', style=discord.ButtonStyle.primary, row=0)
    async def basic_config(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(SetupModal())

    @discord.ui.button(label='🎫 Add Ticket Type', style=discord.ButtonStyle.success, row=0)
    async def add_type(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(TicketTypeModal(self.guild_id))

    @discord.ui.button(label='🚫 Blacklist Log Channel', style=discord.ButtonStyle.secondary, row=1)
    async def bl_log(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(BlacklistSetupModal())

    @discord.ui.button(label='👋 Welcome Message', style=discord.ButtonStyle.secondary, row=1)
    async def welcome_msg(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(WelcomeMessageModal())

    @discord.ui.button(label='🔢 Max Tickets Per User', style=discord.ButtonStyle.secondary, row=1)
    async def max_tickets(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(MaxTicketsModal())

    @discord.ui.button(label='📋 View Current Config', style=discord.ButtonStyle.grey, row=2)
    async def view_config(self, interaction: discord.Interaction, button: discord.ui.Button):
        cfg = db.get_guild_config(self.guild_id)
        types = db.get_ticket_types(self.guild_id)
        types_str = '\n'.join([f"{t.get('emoji','')} **{t['name']}** — {t.get('description','')}" for t in types]) or 'None configured'
        staff_ids = cfg.get('staff_role_ids', [])
        staff_str = ', '.join([f'<@&{r}>' for r in staff_ids]) if staff_ids else 'None'
        e = info_embed('📋 Current Config')
        e.add_field(name='Panel Name', value=cfg.get('panel_name', 'Not set'), inline=True)
        e.add_field(name='Category', value=cfg.get('ticket_category', 'Not set'), inline=True)
        e.add_field(name='Staff Roles', value=staff_str, inline=False)
        e.add_field(name='Transcript Channel', value=f"<#{cfg.get('transcript_channel_id','Not set')}>" if cfg.get('transcript_channel_id') else 'Not set', inline=True)
        e.add_field(name='Stats Channel', value=f"<#{cfg.get('stats_channel_id','Not set')}>" if cfg.get('stats_channel_id') else 'Not set', inline=True)
        e.add_field(name='Max Tickets/Type', value=str(cfg.get('max_tickets_per_type', 2)), inline=True)
        e.add_field(name='Ticket Types', value=types_str, inline=False)
        await interaction.response.send_message(embed=e, ephemeral=True)


# ── /bzmanage Edit Ticket Type View ──────────────────────────────────────────

class ManageTypeSelect(discord.ui.Select):
    def __init__(self, types: list, guild_id: int):
        self.guild_id = guild_id
        options = [
            discord.SelectOption(label=t['name'], emoji=t.get('emoji'), description=t.get('description', '')[:100])
            for t in types
        ]
        super().__init__(placeholder='Select a ticket type to edit...', options=options)

    async def callback(self, interaction: discord.Interaction):
        types = db.get_ticket_types(self.guild_id)
        existing = next((t for t in types if t['name'] == self.values[0]), None)
        if not existing:
            await interaction.response.send_message(embed=error_embed('Type not found.'), ephemeral=True)
            return
        await interaction.response.send_modal(TicketTypeModal(self.guild_id, existing=existing))


class ManageView(discord.ui.View):
    def __init__(self, types: list, guild_id: int):
        super().__init__(timeout=120)
        self.guild_id = guild_id
        if types:
            self.add_item(ManageTypeSelect(types, guild_id))

    @discord.ui.button(label='➕ Add New Type', style=discord.ButtonStyle.success, row=1)
    async def add_new(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(TicketTypeModal(self.guild_id))

    @discord.ui.button(label='🗑️ Delete a Type', style=discord.ButtonStyle.danger, row=1)
    async def delete_type(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message('Use `/bzmanage delete <name>` to delete a ticket type.', ephemeral=True)


# ── Cog ───────────────────────────────────────────────────────────────────────

class SetupCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name='bzsetup', description='Configure the Bandz ticket bot')
    @app_commands.default_permissions(administrator=True)
    async def bzsetup(self, interaction: discord.Interaction):
        e = info_embed(
            '⚙️ Bandz Ticket Setup',
            'Use the buttons below to configure your ticket system.\n\n'
            '**Step 1** — Basic Config (category, panel name, channels)\n'
            '**Step 2** — Add Ticket Types (what users can open)\n'
            '**Step 3** — Set up Blacklist log, Welcome message, Limits\n'
            '**Step 4** — Run `/bzticket` in the channel you want the panel'
        )
        view = SetupView(interaction.guild.id)
        await interaction.response.send_message(embed=e, view=view, ephemeral=True)

    @app_commands.command(name='bzmanage', description='Edit ticket types and bot configuration')
    @app_commands.default_permissions(administrator=True)
    async def bzmanage(self, interaction: discord.Interaction):
        types = db.get_ticket_types(interaction.guild.id)
        if not types:
            await interaction.response.send_message(
                embed=error_embed('No ticket types configured.', 'Use `/bzsetup` first.'),
                ephemeral=True
            )
            return
        e = info_embed('🛠️ Manage Ticket Types', 'Select a type to edit, or add a new one.')
        view = ManageView(types, interaction.guild.id)
        await interaction.response.send_message(embed=e, view=view, ephemeral=True)

    @app_commands.command(name='bzmanage_delete', description='Delete a ticket type')
    @app_commands.describe(name='Name of the ticket type to delete')
    @app_commands.default_permissions(administrator=True)
    async def bzmanage_delete(self, interaction: discord.Interaction, name: str):
        types = db.get_ticket_types(interaction.guild.id)
        new_types = [t for t in types if t['name'].lower() != name.lower()]
        if len(new_types) == len(types):
            await interaction.response.send_message(embed=error_embed(f'No type named "{name}" found.'), ephemeral=True)
            return
        db.set_ticket_types(interaction.guild.id, new_types)
        await interaction.response.send_message(embed=success_embed(f'Deleted ticket type "{name}"'), ephemeral=True)


async def setup(bot):
    await bot.add_cog(SetupCog(bot))
