import time
import discord
from discord.ext import commands

import data


def _embed(title, description, color):
    return discord.Embed(title=title, description=description, color=color)


class Notes(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    async def note(self, ctx, roblox_username: str, *, reason: str):
        key = roblox_username.lower()
        if key not in data.notes:
            data.notes[key] = []
        data.notes[key].append({
            "note": reason,
            "by": str(ctx.author),
            "time": int(time.time())
        })
        data.save_notes()
        await ctx.send(embed=_embed("📝 Note saved!", f"Saved a note for **{roblox_username}**:\n`{reason}`", discord.Color.blue()))

    @commands.command()
    async def notes(self, ctx, roblox_username: str):
        key = roblox_username.lower()
        if key not in data.notes or not data.notes[key]:
            await ctx.send(embed=_embed("📝 No notes yet", f"Nothing written down for **{roblox_username}** yet.", discord.Color.yellow()))
            return

        all_notes = data.notes[key]
        last_10 = all_notes[-10:]

        e = discord.Embed(
            title=f"📝 Notes on {roblox_username}",
            description=f"Showing the last `{len(last_10)}` of `{len(all_notes)}` total notes.",
            color=discord.Color.blue()
        )
        for i, n in enumerate(reversed(last_10), 1):
            e.add_field(
                name=f"Note {i} — by {n['by']}",
                value=f"`{n['note']}` — <t:{n['time']}:R>",
                inline=False
            )
        await ctx.send(embed=e)