import discord
from discord.ext import commands
import os
import asyncio
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
log = logging.getLogger('BandzBot')

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.guilds = True

class BandzBot(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix='!',
            intents=intents,
            help_command=None
        )

    async def setup_hook(self):
        cogs = [
            'cogs.setup',
            'cogs.tickets',
            'cogs.moderation',
            'cogs.transcript',
            'cogs.stats',
            'cogs.saves',
            'cogs.tasks',
        ]
        for cog in cogs:
            try:
                await self.load_extension(cog)
                log.info(f'Loaded cog: {cog}')
            except Exception as e:
                log.error(f'Failed to load cog {cog}: {e}')

        await self.tree.sync()
        log.info('Slash commands synced.')

    async def on_ready(self):
        log.info(f'Logged in as {self.user} (ID: {self.user.id})')
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="📩 Bandz Tickets"
            )
        )

bot = BandzBot()

if __name__ == '__main__':
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        log.error('DISCORD_TOKEN not set in environment.')
        exit(1)
    bot.run(token)
