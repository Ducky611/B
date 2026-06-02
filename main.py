import asyncio
import time
import discord
from discord.ext import commands
from aiohttp import web

import data
import roblox
from config import DISCORD_TOKEN, PREFIX, REQUIRED_ROLE
from commands.sessions import Sessions, run_timer
from commands.info import Info
from commands.notes import Notes
from commands.servers import Servers

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents)


   
@bot.event
async def on_ready():
    print(f"Hey! {bot.user} is online and ready to go!")
    print(f"Picked up {len(data.timers)} saved timers from last session.")
    print(f"Loaded cogs: {[cog for cog in bot.cogs]}")
    print(f"Loaded commands: {[cmd.name for cmd in bot.commands]}")

@bot.command()
async def ping(ctx):
    latency = round(bot.latency * 1000)
    await ctx.send(embed=discord.Embed(
        title="🏓 Pong!",
        description=f"Responding in about `{latency}ms` right now.",
        color=discord.Color.green()
    ))


@bot.command()
async def DuckyHelp(ctx):
    e = discord.Embed(title="🦆 Ducky Help", description="Here's everything I can do for you!", color=discord.Color.yellow())
    e.add_field(name="!add (user) (time)", value="Adds someone and removes them when the timer runs out.\nExample: `!add Builderman 30m` → 3 pauses", inline=False)
    e.add_field(name="!remove (user)", value="Removes someone right away.\nExample: `!remove Builderman`", inline=False)
    e.add_field(name="!pause (user)", value="Removes them and freezes the timer. Uses 1 pause.\nExample: `!pause Builderman`", inline=False)
    e.add_field(name="!resume (user)", value="Re-adds them and starts the timer back up.\nExample: `!resume Builderman`", inline=False)
    e.add_field(name="!set (user) (time)", value="Changes their timer to a new time.\nExample: `!set Builderman 10m`", inline=False)
    e.add_field(name="!extend (user) (time)", value="Adds more time to their session.\nExample: `!extend Builderman 10m`", inline=False)
    e.add_field(name="!addpause (user) (amount)", value="Manually adds pauses.\nExample: `!addpause Builderman 3`", inline=False)
    e.add_field(name="!status (user)", value="Shows time left and pause count.\nExample: `!status Builderman`", inline=False)
    e.add_field(name="!info (user)", value="Shows someone's Roblox profile info.\nExample: `!info Builderman`", inline=False)
    e.add_field(name="!isonline (user)", value="Checks if someone is online on Roblox.\nExample: `!isonline Builderman`", inline=False)
    e.add_field(name="!history (user)", value="Shows how many times they've been added.\nExample: `!history Builderman`", inline=False)
    e.add_field(name="!list", value="Shows everyone currently active.", inline=False)
    e.add_field(name="!clearall", value="Removes everyone and clears all timers.", inline=False)
    e.add_field(name="!block (user)", value="Blocks them on Roblox and removes their session.\nExample: `!block Builderman`", inline=False)
    e.add_field(name="!unblock (user)", value="Unblocks them on Roblox.\nExample: `!unblock Builderman`", inline=False)
    e.add_field(name="!note (user) (text)", value="Writes a note about someone.\nExample: `!note Builderman paid for 1 hour`", inline=False)
    e.add_field(name="!notes (user)", value="Shows the last 10 notes about someone.\nExample: `!notes Builderman`", inline=False)
    e.add_field(name="!lf", value="Shows server timers.", inline=False)
    e.add_field(name="!refresh (server) (time)", value="Sets a server timer.\nExample: `!refresh s1 10m`", inline=False)
    e.add_field(name="!ping", value="Checks response time.", inline=False)
    e.set_footer(text="Pauses: 1 per 10 minutes | Time formats: 10s / 5m / 2h")
    await ctx.send(embed=e)


USAGE = {
    "add":       "!add (user) (time) — e.g. `!add Builderman 30m`",
    "remove":    "!remove (user) — e.g. `!remove Builderman`",
    "pause":     "!pause (user) — e.g. `!pause Builderman`",
    "resume":    "!resume (user) — e.g. `!resume Builderman`",
    "set":       "!set (user) (time) — e.g. `!set Builderman 10m`",
    "extend":    "!extend (user) (time) — e.g. `!extend Builderman 10m`",
    "addpause":  "!addpause (user) (amount) — e.g. `!addpause Builderman 3`",
    "status":    "!status (user) — e.g. `!status Builderman`",
    "info":      "!info (user) — e.g. `!info Builderman`",
    "isonline":  "!isonline (user) — e.g. `!isonline Builderman`",
    "history":   "!history (user) — e.g. `!history Builderman`",
    "block":     "!block (user) — e.g. `!block Builderman`",
    "unblock":   "!unblock (user) — e.g. `!unblock Builderman`",
    "note":      "!note (user) (text) — e.g. `!note Builderman paid for 1 hour`",
    "notes":     "!notes (user) — e.g. `!notes Builderman`",
    "refresh":   "!refresh (server) (time) — e.g. `!refresh s1 10m`",
}

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        cmd = ctx.command.name if ctx.command else None
        usage = USAGE.get(cmd, f"!{cmd}" if cmd else "the command")
        await ctx.send(embed=discord.Embed(
            title="❌ Somethings missing",
            description=f"You're missing something. Usage:\n`{usage}`",
            color=discord.Color.red()
        ))
    elif isinstance(error, commands.CheckFailure):
        pass
    else:
        raise error


async def main():
    async with bot:

        @bot.check
        async def has_required_role(ctx):
            role = discord.utils.get(ctx.author.roles, name=REQUIRED_ROLE)
            if role is None:
                await ctx.send(embed=discord.Embed(
                    title="🚫 No Permission",
                    description=f"You need the **{REQUIRED_ROLE}** role to use this bot.",
                    color=discord.Color.red()
                ))
                return False
            return True

        await bot.add_cog(Sessions(bot))
        await bot.add_cog(Info(bot))
        await bot.add_cog(Notes(bot))
        await bot.add_cog(Servers(bot))
        await bot.start(DISCORD_TOKEN)


async def keep_alive():
    async def handle(request):
        return web.Response(text="OK")
    app = web.Application()
    app.router.add_get("/", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 8080)
    await site.start()

async def run_all():
    await keep_alive()
    await main()

asyncio.run(run_all())