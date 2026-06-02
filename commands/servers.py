import asyncio
import re
import time
import discord
from discord.ext import commands
import data


def _embed(title, description, color):
    return discord.Embed(title=title, description=description, color=color)


def parse_time(time_str):
    match = re.fullmatch(r"(\d+)(s|m|h)", time_str.lower())
    if not match:
        return None
    value, unit = int(match.group(1)), match.group(2)
    return value * {"s": 1, "m": 60, "h": 3600}[unit]


class Servers(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    async def lf(self, ctx):
        s1 = f"<t:{data.server_timers['s1']}:R>" if data.server_timers["s1"] else "Expired"
        s2 = f"<t:{data.server_timers['s2']}:R>" if data.server_timers["s2"] else "Expired"
        await ctx.send(embed=_embed("🖥️ Server Timers", f"**Server 1:** {s1}\n**Server 2:** {s2}", discord.Color.blue()))

    @commands.command()
    async def refresh(self, ctx, server: str, time_str: str):
        server = server.lower()
        if server not in data.server_timers:
            await ctx.send(embed=_embed("❌ Wrong server name", "Use `s1` or `s2`.", discord.Color.red()))
            return

        seconds = parse_time(time_str)
        if seconds is None:
            await ctx.send(embed=_embed("❌ That time doesn't look right", "Try `10s`, `5m`, or `2h`.", discord.Color.red()))
            return

        end_time = int(time.time()) + seconds
        data.server_timers[server] = end_time
        data.save_server_timers()
        await ctx.send(embed=_embed("🔁 Server timer set!", f"**{server.upper()}** will expire <t:{end_time}:R>.", discord.Color.green()))

        await asyncio.sleep(seconds)
        data.server_timers[server] = None
        data.save_server_timers()
        await ctx.send(embed=_embed("⏰ Server expired", f"**{server.upper()}** expired get it up NOW!", discord.Color.orange()))