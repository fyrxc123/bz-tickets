import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional
import time
import utils.db as db
from utils.helpers import success_embed, error_embed, info_embed, ticket_embed, is_staff, send_transcript_to_channel
from utils.transcript import generate_transcript

# ── Question Flow Modal ───────────────────────────────────────────────────────

class QuestionsModal(discord.ui.Modal):
    def __init__(self, ticket_type: dict, guild_id: int, user: discord.Member):
        super().__init__(title=f'Open: {ticket_type["name"]}')
        self.ticket_type = ticket_type
        self.guild_id = guild_id
        self.user = user
        self.answers = {}

        questions = ticket_type.get('questions', [])[:5]  # Discord max 5 inputs
        self.inputs = []
        for i, q in enumerate(questions):
            inp = discord.ui.TextInput(
                label=q[:45],
                style=discord.TextStyle.paragraph if i == 0 else discord.TextStyle.short,
                required=True,
                max_length=1000
            )
            self.add_item(inp)
            self.inputs.append(inp)

    async def on_submit(self, interaction: discord.Interaction):
        answers = {self.inputs[i].label: self.inputs[i].value for i in range(len(self.inputs))}
        await interaction.response.defer(ephemeral=True)
        await create_ticket_channel(interaction, self.ticket_type, self.guild_id, answers)


# ── Ticket Dropdown ───────────────────────────────────────────────────────────

class TicketSelect(discord.ui.Select):
    def __init__(self, types: list):
        options = []
        for t in types:
            options.append(discord.SelectOption(
                label=t['name'],
                description=t.get('description', '')[:100],
                emoji=t.get('emoji', '🎫'),
                value=t['name']
            ))
        super().__init__(
            placeholder='📩 Select a ticket type...',
            options=options,
            custom_id='ticket_select_persistent'
        )

    async def callback(self, interaction: discord.Interaction):
        guild_id = interaction.guild.id
        cfg = db.get_guild_config(guild_id)
        types = db.get_ticket_types(guild_id)
        selected = next((t for t in types if t['name'] == self.values[0]), None)
        if not selected:
            await interaction.response.send_message(embed=error_embed('Ticket type not found.'), ephemeral=True)
            return

        # Blacklist check
        bl = db.is_blacklisted(guild_id, interaction.user.id)
        if bl:
            e = error_embed('You are blacklisted from opening tickets.', f'**Reason:** {bl.get("reason","No reason")}')
            await interaction.response.send_message(embed=e, ephemeral=True)
            return

        # Max tickets check
        max_t = cfg.get('max_tickets_per_type', 2)
        open_tickets = db.get_user_open_tickets(guild_id, interaction.user.id, selected['name'])
        if len(open_tickets) >= max_t:
            await interaction.response.send_message(
                embed=error_embed('Max tickets reached', f'You already have {len(open_tickets)}/{max_t} open tickets of this type.'),
                ephemeral=True
            )
            return

        if selected.get('questions'):
            await interaction.response.send_modal(QuestionsModal(selected, guild_id, interaction.user))
        else:
            await interaction.response.defer(ephemeral=True)
            await create_ticket_channel(interaction, selected, guild_id, {})


class TicketPanelView(discord.ui.View):
    def __init__(self, types: list):
        super().__init__(timeout=None)
        self.add_item(TicketSelect(types))


# ── Create Ticket Channel ─────────────────────────────────────────────────────

async def create_ticket_channel(interaction: discord.Interaction, ticket_type: dict, guild_id: int, answers: dict):
    guild = interaction.guild
    cfg = db.get_guild_config(guild_id)
    user = interaction.user

    # Find or create category
    cat_name = cfg.get('ticket_category', 'tickets')
    category = discord.utils.get(guild.categories, name=cat_name)
    if not category:
        category = await guild.create_category(cat_name)

    ticket_num = db.get_next_ticket_number(guild_id)
    username = user.name.lower().replace(' ', '-')[:20]
    ch_name = f'bz-{username}'

    # Overwrites
    staff_role_ids = cfg.get('staff_role_ids', [])
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        user: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, embed_links=True),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, manage_messages=True),
    }
    for rid in staff_role_ids:
        role = guild.get_role(rid)
        if role:
            overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, embed_links=True)

    # Moderation role
    mod_role = guild.get_role(1510746934502227979)
    if mod_role:
        overwrites[mod_role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True)

    channel = await guild.create_text_channel(ch_name, category=category, overwrites=overwrites)

    # Save ticket
    ticket = {
        'channel_id': channel.id,
        'user_id': user.id,
        'guild_id': guild_id,
        'ticket_type': ticket_type['name'],
        'number': ticket_num,
        'status': 'open',
        'created_at': time.time(),
        'last_message_at': time.time(),
        'answers': answers,
        'added_users': [],
        'added_roles': []
    }
    db.save_ticket(guild_id, channel.id, ticket)

    # Welcome embed
    welcome_msg = cfg.get('welcome_message', 'Welcome {user}! A staff member will assist you shortly.')
    welcome_msg = welcome_msg.replace('{user}', user.mention)

    e = discord.Embed(
        title=f'{ticket_type.get("emoji","🎫")} {ticket_type["name"]} — #{ticket_num:04d}',
        description=welcome_msg,
        color=0x5865F2
    )
    e.set_footer(text='Use /close to close this ticket | /transcript to get a transcript')
    e.set_thumbnail(url=user.display_avatar.url)

    if answers:
        for q, a in answers.items():
            e.add_field(name=q, value=a[:1024], inline=False)

    # Ping staff
    pings = user.mention
    for rid in staff_role_ids:
        pings += f' <@&{rid}>'
    if mod_role:
        pings += f' {mod_role.mention}'

    await channel.send(content=pings, embed=e, view=TicketControlView())
    await interaction.followup.send(
        embed=success_embed('Ticket Created!', f'Your ticket has been opened: {channel.mention}'),
        ephemeral=True
    )


# ── Ticket Controls (in-channel) ──────────────────────────────────────────────

class CloseConfirmView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=60)

    @discord.ui.button(label='✅ Confirm Close', style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await do_close_ticket(interaction)
        self.stop()

    @discord.ui.button(label='❌ Cancel', style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message('Close cancelled.', ephemeral=True)
        self.stop()


class TicketControlView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label='🔒 Close Ticket', style=discord.ButtonStyle.danger, custom_id='ticket_close_btn')
    async def close_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        ticket = db.get_ticket(interaction.guild.id, interaction.channel.id)
        if not ticket:
            await interaction.response.send_message(embed=error_embed('Not a ticket channel.'), ephemeral=True)
            return
        cfg = db.get_guild_config(interaction.guild.id)
        staff_role_ids = cfg.get('staff_role_ids', [])
        if not is_staff(interaction.user, staff_role_ids) and interaction.user.id != ticket.get('user_id'):
            await interaction.response.send_message(embed=error_embed('No permission.'), ephemeral=True)
            return
        await interaction.response.send_message(
            embed=info_embed('Close Ticket', 'Are you sure you want to close this ticket?'),
            view=CloseConfirmView(),
            ephemeral=True
        )


async def do_close_ticket(interaction: discord.Interaction):
    guild = interaction.guild
    channel = interaction.channel
    ticket = db.get_ticket(guild.id, channel.id)
    if not ticket:
        await interaction.response.send_message(embed=error_embed('Not a ticket channel.'), ephemeral=True)
        return

    cfg = db.get_guild_config(guild.id)
    await interaction.response.defer(ephemeral=True)

    # Generate transcript
    filepath = await generate_transcript(channel, ticket)

    # Send to transcript channel
    transcript_ch_id = cfg.get('transcript_channel_id')
    if transcript_ch_id:
        await send_transcript_to_channel(interaction.client, guild, transcript_ch_id, ticket, channel.name, filepath, interaction.user)

    # Notify user via DM
    user = guild.get_member(ticket.get('user_id'))
    if user:
        try:
            e = info_embed(f'🎫 Your ticket #{ticket.get("number",0):04d} has been closed', f'Closed by {interaction.user.mention}')
            await user.send(embed=e, file=discord.File(filepath))
        except Exception:
            pass

    # Update stats
    db.increment_staff_stat(guild.id, interaction.user.id)

    # Mark closed
    ticket['status'] = 'closed'
    db.save_ticket(guild.id, channel.id, ticket)
    db.delete_ticket(guild.id, channel.id)

    # Update stats embed
    from cogs.stats import update_stats_embed
    await update_stats_embed(interaction.client, guild)

    await interaction.followup.send(embed=success_embed('Ticket closing...'), ephemeral=True)
    await channel.delete(reason=f'Ticket closed by {interaction.user}')


# ── Cog ───────────────────────────────────────────────────────────────────────

class TicketsCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Register persistent views
        bot.add_view(TicketControlView())

    @app_commands.command(name='bzticket', description='Post the ticket panel in this channel')
    @app_commands.default_permissions(administrator=True)
    async def bzticket(self, interaction: discord.Interaction):
        types = db.get_ticket_types(interaction.guild.id)
        if not types:
            await interaction.response.send_message(
                embed=error_embed('No ticket types configured.', 'Run `/bzsetup` first.'),
                ephemeral=True
            )
            return
        cfg = db.get_guild_config(interaction.guild.id)
        panel_name = cfg.get('panel_name', 'Bandz Tickets')
        e = discord.Embed(
            title=f'🎫 {panel_name}',
            description='Select a category from the dropdown below to open a support ticket.\n\n' +
                        '\n'.join([f'{t.get("emoji","🎫")} **{t["name"]}** — {t.get("description","")}' for t in types]),
            color=0x5865F2
        )
        e.set_footer(text='You can have a max of 2 open tickets per category.')
        view = TicketPanelView(types)
        await interaction.response.send_message('✅ Panel posted!', ephemeral=True)
        await interaction.channel.send(embed=e, view=view)

    @app_commands.command(name='close', description='Close the current ticket')
    async def close(self, interaction: discord.Interaction):
        ticket = db.get_ticket(interaction.guild.id, interaction.channel.id)
        if not ticket:
            await interaction.response.send_message(embed=error_embed('This is not a ticket channel.'), ephemeral=True)
            return
        cfg = db.get_guild_config(interaction.guild.id)
        staff_role_ids = cfg.get('staff_role_ids', [])
        if not is_staff(interaction.user, staff_role_ids) and interaction.user.id != ticket.get('user_id'):
            await interaction.response.send_message(embed=error_embed('You do not have permission to close this ticket.'), ephemeral=True)
            return
        await interaction.response.send_message(
            embed=info_embed('🔒 Close Ticket', 'Click confirm to close and archive this ticket.'),
            view=CloseConfirmView()
        )

    @app_commands.command(name='add', description='Add a user or role to this ticket')
    @app_commands.describe(user='User to add', role='Role to add')
    async def add(self, interaction: discord.Interaction, user: Optional[discord.Member] = None, role: Optional[discord.Role] = None):
        ticket = db.get_ticket(interaction.guild.id, interaction.channel.id)
        if not ticket:
            await interaction.response.send_message(embed=error_embed('Not a ticket channel.'), ephemeral=True)
            return
        cfg = db.get_guild_config(interaction.guild.id)
        if not is_staff(interaction.user, cfg.get('staff_role_ids', [])):
            await interaction.response.send_message(embed=error_embed('Staff only.'), ephemeral=True)
            return
        if user:
            await interaction.channel.set_permissions(user, view_channel=True, send_messages=True)
            ticket.setdefault('added_users', [])
            ticket['added_users'].append(user.id)
            db.save_ticket(interaction.guild.id, interaction.channel.id, ticket)
            await interaction.response.send_message(embed=success_embed(f'Added {user.mention} to the ticket.'))
        elif role:
            await interaction.channel.set_permissions(role, view_channel=True, send_messages=True)
            ticket.setdefault('added_roles', [])
            ticket['added_roles'].append(role.id)
            db.save_ticket(interaction.guild.id, interaction.channel.id, ticket)
            await interaction.response.send_message(embed=success_embed(f'Added {role.mention} to the ticket.'))
        else:
            await interaction.response.send_message(embed=error_embed('Provide a user or role.'), ephemeral=True)

    @app_commands.command(name='transcript', description='Get a transcript of this ticket')
    async def transcript(self, interaction: discord.Interaction):
        ticket = db.get_ticket(interaction.guild.id, interaction.channel.id)
        if not ticket:
            await interaction.response.send_message(embed=error_embed('Not a ticket channel.'), ephemeral=True)
            return
        cfg = db.get_guild_config(interaction.guild.id)
        if not is_staff(interaction.user, cfg.get('staff_role_ids', [])) and interaction.user.id != ticket.get('user_id'):
            await interaction.response.send_message(embed=error_embed('No permission.'), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        filepath = await generate_transcript(interaction.channel, ticket)
        await interaction.followup.send(
            embed=success_embed('Transcript Generated'),
            file=discord.File(filepath),
            ephemeral=True
        )

    @app_commands.command(name='rebrand', description='Rebrand the bot panel appearance')
    @app_commands.describe(image='Image URL for panel', name='New panel name', color='Hex color (e.g. #5865F2)')
    @app_commands.default_permissions(administrator=True)
    async def rebrand(self, interaction: discord.Interaction, name: Optional[str] = None, color: Optional[str] = None, image: Optional[str] = None):
        cfg = db.get_guild_config(interaction.guild.id)
        if name:
            cfg['panel_name'] = name
        if color:
            color_clean = color.replace('#', '')
            try:
                cfg['panel_color'] = int(color_clean, 16)
            except ValueError:
                await interaction.response.send_message(embed=error_embed('Invalid hex color.'), ephemeral=True)
                return
        if image:
            cfg['panel_image'] = image
        db.set_guild_config(interaction.guild.id, cfg)
        await interaction.response.send_message(embed=success_embed('Panel rebranded!', f'Name: {name or "unchanged"} | Color: {color or "unchanged"}'), ephemeral=True)

    @app_commands.command(name='bzhelp', description='List all Bandz bot commands')
    async def bzhelp(self, interaction: discord.Interaction):
        e = discord.Embed(title='📖 Bandz Ticket Bot — Command List', color=0x5865F2)
        e.add_field(name='🎫 Ticket Commands', value=(
            '`/close` — Close current ticket (confirm required)\n'
            '`/transcript` — Get HTML transcript\n'
            '`/add user/role` — Add someone to ticket\n'
        ), inline=False)
        e.add_field(name='⚙️ Admin Commands', value=(
            '`/bzsetup` — Configure the bot\n'
            '`/bzmanage` — Edit ticket types\n'
            '`/bzticket` — Post the ticket panel\n'
            '`/rebrand` — Change panel name/color/image\n'
            '`/blacklist` — Blacklist a user\n'
            '`/unblacklist` — Remove blacklist\n'
            '`/bzsave` — Save current config\n'
            '`/bzload` — Load a saved config\n'
        ), inline=False)
        e.add_field(name='📊 Other', value=(
            '`/bzhelp` — This message\n'
        ), inline=False)
        e.set_footer(text='Bandz Ticket Bot | Moderation Role Enforced')
        await interaction.response.send_message(embed=e, ephemeral=True)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        """Auto-close ticket if user leaves the server."""
        guild = member.guild
        tickets = db.get_all_tickets(guild.id)
        cfg = db.get_guild_config(guild.id)
        for ch_id, ticket in tickets.items():
            if ticket.get('user_id') == member.id and ticket.get('status') == 'open':
                channel = guild.get_channel(int(ch_id))
                if channel:
                    e = info_embed(
                        '🚪 User Left Server',
                        f'The ticket owner <@{member.id}> has left the server. This ticket will be closed and archived.'
                    )
                    try:
                        filepath = await generate_transcript(channel, ticket)
                        transcript_ch_id = cfg.get('transcript_channel_id')
                        if transcript_ch_id:
                            await send_transcript_to_channel(self.bot, guild, transcript_ch_id, ticket, channel.name, filepath, guild.me)
                        ticket['status'] = 'closed'
                        db.save_ticket(guild.id, int(ch_id), ticket)
                        db.delete_ticket(guild.id, int(ch_id))
                        await channel.send(embed=e)
                        await channel.delete(reason='User left server')
                    except Exception as ex:
                        pass

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        ticket = db.get_ticket(message.guild.id, message.channel.id)
        if ticket and ticket.get('status') == 'open':
            ticket['last_message_at'] = time.time()
            db.save_ticket(message.guild.id, message.channel.id, ticket)


async def setup(bot):
    await bot.add_cog(TicketsCog(bot))
