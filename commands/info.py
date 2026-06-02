import discord
from discord.ext import commands

import data
import roblox


def _embed(title, description, color):
    return discord.Embed(title=title, description=description, color=color)


class Info(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    async def info(self, ctx, roblox_username: str):
        await ctx.send(embed=_embed("🔍 Looking them up...", f"Grabbing info on **{roblox_username}**.", discord.Color.blue()))

        user_id = await roblox.get_user_id(roblox_username)
        if not user_id:
            await ctx.send(embed=_embed("❌ Couldn't find them", f"Couldn't find **{roblox_username}** on Roblox.", discord.Color.red()))
            return

        profile = await roblox.get_user_info(user_id)
        display_name = profile.get("displayName", roblox_username)
        created = profile.get("created", "Unknown")[:10]
        description = profile.get("description") or "No description"
        banned = "Yes ⚠️" if profile.get("isBanned") else "No ✅"

        e = discord.Embed(title=f"👤 {roblox_username}'s Profile", color=discord.Color.blue())
        e.add_field(name="Display Name", value=display_name, inline=False)
        e.add_field(name="User ID", value=f"`{user_id}`", inline=False)
        e.add_field(name="Account Created", value=created, inline=False)
        e.add_field(name="Banned", value=banned, inline=False)
        e.add_field(name="Description", value=description[:200], inline=False)
        e.add_field(name="Profile", value=f"https://www.roblox.com/users/{user_id}/profile", inline=False)
        await ctx.send(embed=e)

    @commands.command()
    async def isonline(self, ctx, roblox_username: str):
        await ctx.send(embed=_embed("🔍 Checking...", f"Seeing if **{roblox_username}** is online.", discord.Color.blue()))

        user_id = await roblox.get_user_id(roblox_username)
        if not user_id:
            await ctx.send(embed=_embed("❌ Couldn't find them", f"Couldn't find **{roblox_username}** on Roblox.", discord.Color.red()))
            return

        presence = await roblox.get_presence(user_id)
        status = presence.get("userPresenceType", 0)
        last_online = presence.get("lastOnline", "Unknown")
        game = presence.get("lastLocation", "Unknown")

        states = {
            0: ("😴 Offline", discord.Color.greyple()),
            1: ("🌐 Online on Roblox website", discord.Color.green()),
            2: (f"🎮 In game — {game}", discord.Color.green()),
            3: ("🔧 In Roblox Studio", discord.Color.blue()),
        }
        state, color = states.get(status, ("❓ Unknown", discord.Color.greyple()))

        e = discord.Embed(title=f"🟢 {roblox_username}'s Status", color=color)
        e.add_field(name="Status", value=state, inline=False)
        e.add_field(name="Last Online", value=last_online[:10] if last_online != "Unknown" else "Unknown", inline=False)
        await ctx.send(embed=e)

    @commands.command()
    async def history(self, ctx, roblox_username: str):
        key = roblox_username.lower()
        if key not in data.history:
            await ctx.send(embed=_embed("📜 No history", f"**{roblox_username}** hasn't been added before.", discord.Color.yellow()))
            return

        entry = data.history[key]
        last_added = f"<t:{entry['last_added']}:R>" if entry["last_added"] else "N/A"
        await ctx.send(embed=_embed(
            f"📜 {roblox_username}'s history",
            f"They've been added **{entry['count']}** time(s).\nLast added: {last_added}",
            discord.Color.blue()
        ))