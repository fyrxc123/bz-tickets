import discord
from discord.ext import commands, tasks
import time
import utils.db as db
from utils.helpers import info_embed, send_transcript_to_channel
from utils.transcript import generate_transcript
import logging

log = logging.getLogger('BandzBot.Tasks')

INACTIVITY_WARNING_DAYS = 3   # Warn after 3 days of no messages
INACTIVITY_CLOSE_DAYS = 4     # Close 1 day after warning (4 days total)
CHECK_INTERVAL_MINUTES = 30


class TasksCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.warned_tickets: set = set()  # channel_ids that have been warned
        self.inactivity_check.start()

    def cog_unload(self):
        self.inactivity_check.cancel()

    @tasks.loop(minutes=CHECK_INTERVAL_MINUTES)
    async def inactivity_check(self):
        now = time.time()
        warning_threshold = INACTIVITY_WARNING_DAYS * 86400
        close_threshold = INACTIVITY_CLOSE_DAYS * 86400

        for guild in self.bot.guilds:
            tickets = db.get_all_tickets(guild.id)
            cfg = db.get_guild_config(guild.id)

            for ch_id, ticket in list(tickets.items()):
                if ticket.get('status') != 'open':
                    continue

                channel = guild.get_channel(int(ch_id))
                if not channel:
                    db.delete_ticket(guild.id, int(ch_id))
                    continue

                last_msg = ticket.get('last_message_at', ticket.get('created_at', now))
                elapsed = now - last_msg

                user_id = ticket.get('user_id')
                user = guild.get_member(user_id)

                if elapsed >= close_threshold and int(ch_id) in self.warned_tickets:
                    # Auto-close
                    log.info(f'Auto-closing inactive ticket {ch_id} in guild {guild.id}')
                    try:
                        filepath = await generate_transcript(channel, ticket)
                        transcript_ch_id = cfg.get('transcript_channel_id')
                        if transcript_ch_id:
                            await send_transcript_to_channel(
                                self.bot, guild, transcript_ch_id,
                                ticket, channel.name, filepath, guild.me
                            )
                        ticket['status'] = 'closed'
                        db.save_ticket(guild.id, int(ch_id), ticket)
                        db.delete_ticket(guild.id, int(ch_id))
                        self.warned_tickets.discard(int(ch_id))

                        # DM user
                        if user:
                            try:
                                e = info_embed(
                                    '🎫 Ticket Auto-Closed',
                                    f'Your ticket **#{ticket.get("number",0):04d}** was closed due to inactivity (no messages for {INACTIVITY_CLOSE_DAYS} days).'
                                )
                                await user.send(embed=e)
                            except Exception:
                                pass

                        await channel.delete(reason='Auto-closed due to inactivity')
                    except Exception as e:
                        log.error(f'Error auto-closing ticket {ch_id}: {e}')

                elif elapsed >= warning_threshold and int(ch_id) not in self.warned_tickets:
                    # Send warning
                    try:
                        self.warned_tickets.add(int(ch_id))
                        e = discord.Embed(
                            title='⚠️ Inactivity Warning',
                            description=(
                                f'{user.mention if user else "User"}, this ticket has been inactive for **{INACTIVITY_WARNING_DAYS} days**.\n\n'
                                f'If there is no activity within **24 hours**, this ticket will be automatically closed and archived.'
                            ),
                            color=0xFEE75C
                        )
                        await channel.send(embed=e)
                        log.info(f'Sent inactivity warning for ticket {ch_id}')
                    except Exception as ex:
                        log.error(f'Error sending inactivity warning {ch_id}: {ex}')

    @inactivity_check.before_loop
    async def before_inactivity(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(TasksCog(bot))
