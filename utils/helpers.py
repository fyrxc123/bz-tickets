import discord
from discord import app_commands
from typing import Optional
import os

MODERATION_ROLE_ID = 1510746934502227979

def is_staff(member: discord.Member, staff_role_ids: list) -> bool:
    member_role_ids = [r.id for r in member.roles]
    return (
        member.guild_permissions.administrator
        or MODERATION_ROLE_ID in member_role_ids
        or any(rid in member_role_ids for rid in staff_role_ids)
    )

def success_embed(title: str, description: str = '', color: int = 0x57F287) -> discord.Embed:
    e = discord.Embed(title=f'✅ {title}', description=description, color=color)
    return e

def error_embed(title: str, description: str = '') -> discord.Embed:
    e = discord.Embed(title=f'❌ {title}', description=description, color=0xED4245)
    return e

def info_embed(title: str, description: str = '', color: int = 0x5865F2) -> discord.Embed:
    e = discord.Embed(title=title, description=description, color=color)
    return e

def ticket_embed(title: str, description: str, color: int = 0x5865F2, footer: str = None) -> discord.Embed:
    e = discord.Embed(title=title, description=description, color=color)
    if footer:
        e.set_footer(text=footer)
    return e

async def send_transcript_to_channel(
    bot,
    guild: discord.Guild,
    transcript_channel_id: int,
    ticket: dict,
    channel_name: str,
    filepath: str,
    closer: discord.Member
):
    ch = guild.get_channel(transcript_channel_id)
    if not ch:
        return
    user = guild.get_member(ticket.get('user_id'))
    user_str = user.mention if user else f"<@{ticket.get('user_id')}>"
    e = discord.Embed(
        title=f"📋 Transcript — #{channel_name}",
        color=0x5865F2
    )
    e.add_field(name="Opened By", value=user_str, inline=True)
    e.add_field(name="Closed By", value=closer.mention, inline=True)
    e.add_field(name="Ticket Type", value=ticket.get('ticket_type', 'N/A'), inline=True)
    e.add_field(name="Ticket #", value=f"#{ticket.get('number', 0):04d}", inline=True)
    try:
        await ch.send(embed=e, file=discord.File(filepath))
    except Exception:
        await ch.send(embed=e)
