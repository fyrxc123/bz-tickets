import discord
import os
import re
from datetime import datetime
from typing import Optional

TRANSCRIPT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'transcripts')
os.makedirs(TRANSCRIPT_DIR, exist_ok=True)

def sanitize(text: str) -> str:
    return re.sub(r'[^\w\s\-.]', '', text)[:50]

async def generate_transcript(channel: discord.TextChannel, ticket: dict) -> str:
    messages = []
    async for msg in channel.history(limit=None, oldest_first=True):
        messages.append(msg)

    opened_ts = datetime.fromtimestamp(ticket.get('created_at', 0)).strftime('%Y-%m-%d %H:%M:%S UTC')
    closed_ts = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')
    ticket_type = ticket.get('ticket_type', 'Unknown')
    ticket_num = ticket.get('number', '???')

    rows = ''
    for msg in messages:
        if msg.author.bot and not msg.embeds and not msg.attachments:
            continue
        time_str = msg.created_at.strftime('%Y-%m-%d %H:%M:%S')
        avatar_url = str(msg.author.display_avatar.url)
        name = discord.utils.escape_markdown(msg.author.display_name)
        content = discord.utils.escape_mentions(msg.content or '')
        content = content.replace('\n', '<br>')

        attachments_html = ''
        for att in msg.attachments:
            if att.content_type and att.content_type.startswith('image'):
                attachments_html += f'<img src="{att.url}" alt="attachment" style="max-width:400px;max-height:300px;border-radius:6px;margin-top:6px;display:block;">'
            else:
                attachments_html += f'<a href="{att.url}" target="_blank" style="color:#00aff4;">{att.filename}</a><br>'

        embeds_html = ''
        for embed in msg.embeds:
            title = embed.title or ''
            desc = embed.description or ''
            embeds_html += f'''
            <div style="border-left:4px solid {str(embed.color) if embed.color else "#5865F2"};padding:8px 12px;background:#2b2d31;border-radius:4px;margin-top:6px;">
                {f"<strong>{title}</strong><br>" if title else ""}
                {desc}
            </div>'''

        is_bot = msg.author.bot
        row_class = 'bot-msg' if is_bot else 'user-msg'

        rows += f'''
        <div class="message {row_class}">
            <img class="avatar" src="{avatar_url}" alt="avatar">
            <div class="msg-body">
                <div class="msg-header">
                    <span class="username" style="color:{'#5865F2' if is_bot else '#ffffff'}">{name}</span>
                    {"<span class='bot-badge'>BOT</span>" if is_bot else ""}
                    <span class="timestamp">{time_str}</span>
                </div>
                {f'<div class="msg-content">{content}</div>' if content else ''}
                {attachments_html}
                {embeds_html}
            </div>
        </div>'''

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Transcript — {channel.name}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #313338; color: #dcddde; font-family: 'gg sans', 'Noto Sans', Arial, sans-serif; font-size: 15px; }}
  .header {{ background: #1e1f22; padding: 24px 32px; border-bottom: 1px solid #1a1b1e; display:flex; align-items:center; gap:16px; }}
  .header-icon {{ font-size: 36px; }}
  .header-title {{ font-size: 22px; font-weight: 700; color: #fff; }}
  .header-sub {{ font-size: 13px; color: #b5bac1; margin-top: 2px; }}
  .meta-bar {{ background: #2b2d31; padding: 14px 32px; display: flex; gap: 32px; flex-wrap: wrap; border-bottom: 1px solid #1a1b1e; }}
  .meta-item {{ display: flex; flex-direction: column; }}
  .meta-label {{ font-size: 11px; font-weight: 700; text-transform: uppercase; color: #b5bac1; letter-spacing: .5px; }}
  .meta-value {{ font-size: 14px; color: #fff; margin-top: 2px; }}
  .messages {{ padding: 16px 32px; max-width: 900px; margin: 0 auto; }}
  .message {{ display: flex; gap: 14px; padding: 6px 0; margin-bottom: 2px; }}
  .message:hover {{ background: rgba(255,255,255,.03); border-radius: 4px; padding-left: 4px; }}
  .avatar {{ width: 40px; height: 40px; border-radius: 50%; flex-shrink: 0; margin-top: 2px; }}
  .msg-body {{ flex: 1; min-width: 0; }}
  .msg-header {{ display: flex; align-items: baseline; gap: 8px; margin-bottom: 2px; }}
  .username {{ font-weight: 600; font-size: 15px; }}
  .bot-badge {{ background: #5865F2; color: #fff; font-size: 10px; font-weight: 700; padding: 1px 5px; border-radius: 3px; text-transform: uppercase; }}
  .timestamp {{ font-size: 11px; color: #87898e; }}
  .msg-content {{ color: #dcddde; line-height: 1.5; word-break: break-word; }}
  .footer {{ text-align: center; padding: 24px; color: #87898e; font-size: 12px; border-top: 1px solid #1a1b1e; margin-top: 24px; }}
  .badge {{ display: inline-block; background: #5865F2; color: white; border-radius: 12px; padding: 2px 10px; font-size: 12px; font-weight:600; }}
</style>
</head>
<body>
<div class="header">
  <div class="header-icon">🎫</div>
  <div>
    <div class="header-title">#{channel.name}</div>
    <div class="header-sub">Bandz Ticket System — Transcript</div>
  </div>
</div>
<div class="meta-bar">
  <div class="meta-item"><span class="meta-label">Ticket Type</span><span class="meta-value">{ticket_type}</span></div>
  <div class="meta-item"><span class="meta-label">Ticket #</span><span class="meta-value">#{ticket_num:04d}</span></div>
  <div class="meta-item"><span class="meta-label">Opened</span><span class="meta-value">{opened_ts}</span></div>
  <div class="meta-item"><span class="meta-label">Closed</span><span class="meta-value">{closed_ts}</span></div>
  <div class="meta-item"><span class="meta-label">Total Messages</span><span class="meta-value">{len(messages)}</span></div>
</div>
<div class="messages">
  {rows}
</div>
<div class="footer">
  Generated by Bandz Ticket Bot &bull; {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}
</div>
</body>
</html>'''

    filename = f"{sanitize(channel.name)}-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}.html"
    filepath = os.path.join(TRANSCRIPT_DIR, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(html)

    return filepath
