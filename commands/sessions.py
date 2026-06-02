import asyncio
import re
import time
import discord
from discord.ext import commands

import data
import roblox
from config import PAUSE_INTERVAL, CATEGORY_ACTIVE, CATEGORY_PAUSED, CATEGORY_COMPLETED, CHANNEL_PREFIX, CHANNEL_PREFIXES


_tasks: dict = {}


def _pauses_for(seconds):
    return seconds // PAUSE_INTERVAL


def _embed(title, description, color):
    return discord.Embed(title=title, description=description, color=color)


def parse_time(time_str):
    match = re.fullmatch(r"(\d+)(s|m|h)", time_str.lower())
    if not match:
        return None
    value, unit = int(match.group(1)), match.group(2)
    return value * {"s": 1, "m": 60, "h": 3600}[unit]


def _safe_channel_name(name):
    return re.sub(r"[^a-z0-9\-_]", "", name.lower().replace(" ", "-"))


def _detect_slot(channel_name):
    for prefix in CHANNEL_PREFIXES:
        safe = _safe_channel_name(prefix)
        if channel_name.startswith(safe):
            return safe
    return _safe_channel_name(CHANNEL_PREFIX)


async def _move_channel(channel, name, category_name):
    safe_name = _safe_channel_name(name)
    prefix = _safe_channel_name(CHANNEL_PREFIX)
    if channel.category and "mrr" in channel.category.name.lower():
        print(f"[move_channel] skipped — '{channel.name}' is in an MRR category")
        return
    valid_prefixes = [_safe_channel_name(p) for p in CHANNEL_PREFIXES]
    if not (channel.name.startswith("ticket") or any(channel.name.startswith(p) for p in valid_prefixes)):
        print(f"[move_channel] skipped — channel name '{channel.name}' is not a ticket")
        return
    try:
        category = discord.utils.get(channel.guild.categories, name=category_name)
        if category is None:
            print(f"[move_channel] category '{category_name}' not found")
            return
        await channel.edit(name=safe_name, category=category)
        print(f"[move_channel] renamed to '{safe_name}' and moved to '{category_name}'")
    except Exception as e:
        print(f"[move_channel] error: {e}")


_bot = None


def _start_timer(key, username, user_id, channel_id):
    if key in _tasks and not _tasks[key].done():
        _tasks[key].cancel()
    task = asyncio.create_task(run_timer(key, username, user_id, channel_id))
    _tasks[key] = task


async def run_timer(key, username, user_id, channel_id):
    while True:
        await asyncio.sleep(1)
        if key not in data.timers:
            print(f"[run_timer] {key} — timer removed, exiting")
            return
        if _tasks.get(key) != asyncio.current_task():
            print(f"[run_timer] {key} — replaced by newer task, exiting")
            return
        if data.timers[key]["paused"]:
            continue
        if int(time.time()) >= data.timers[key]["end_time"]:
            print(f"[run_timer] {key} — timer expired, proceeding to remove")
            break

    if key not in data.timers:
        print(f"[run_timer] {key} — timer gone after loop, exiting")
        return
    if _tasks.get(key) != asyncio.current_task():
        print(f"[run_timer] {key} — replaced after loop, exiting")
        return

    channel = _bot.get_channel(channel_id)
    time_str = data.timers[key]["time_str"]
    print(f"[run_timer] {key} — calling unfriend for user_id={user_id}")
    removed = await roblox.remove_friend(user_id)
    print(f"[run_timer] {key} — unfriend result: {removed}")

    if removed:
        e = discord.Embed(title="👋 Time's Up!", color=discord.Color.red())
        e.description = f"Hey **{username}**, your session has come to an end. Thanks for your time!"
        e.add_field(name="Who", value=username, inline=False)
        e.add_field(name="How long they were in", value=f"`{time_str}`", inline=False)
        e.add_field(name="What happened", value="Removed from the friend list ✅", inline=False)
        if channel:
            await channel.send(embed=e)
            await _move_channel(channel, f"{_detect_slot(channel.name)}-{username.lower()}-completed", CATEGORY_COMPLETED)
    else:
        if channel:
            await channel.send(embed=_embed(
                "🤔 Hmm, something went wrong",
                f"Tried to remove **{username}** but they may have already left on their own.",
                discord.Color.yellow()
            ))

    data.timers.pop(key, None)
    data.save_timers()
    _tasks.pop(key, None)


class Sessions(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        global _bot
        _bot = bot

    @commands.command()
    async def add(self, ctx, roblox_username: str, time_str: str):
        slot = _detect_slot(ctx.channel.name)

        seconds = parse_time(time_str)
        if seconds is None:
            await ctx.send(embed=_embed("❌ That time doesn't look right", "Try `10s`, `5m`, or `2h`.", discord.Color.red()))
            return

        await ctx.send(embed=_embed("🔍 Looking them up...", f"Searching for **{roblox_username}** on Roblox.", discord.Color.blue()))

        user_id = await roblox.get_user_id(roblox_username)
        if not user_id:
            await ctx.send(embed=_embed("❌ Couldn't find them", f"Couldn't find **{roblox_username}** on Roblox.", discord.Color.red()))
            return

        success = await roblox.send_friend_request(user_id)
        if not success:
            await ctx.send(embed=_embed("❌ Friend request didn't go through", f"Something went wrong sending the request to **{roblox_username}**. Your cookie might be expired.", discord.Color.red()))
            return

        bot_username = await roblox.get_bot_username()
        key = roblox_username.lower()
        end_time = int(time.time()) + seconds
        pauses = _pauses_for(seconds)

        data.timers[key] = {
            "username": roblox_username,
            "paused": False,
            "pauses_left": pauses,
            "seconds": seconds,
            "user_id": user_id,
            "time_str": time_str,
            "end_time": end_time,
            "channel_id": ctx.channel.id
        }
        data.save_timers()

        if key not in data.history:
            data.history[key] = {"count": 0, "last_added": None}
        data.history[key]["count"] += 1
        data.history[key]["last_added"] = int(time.time())
        data.save_history()

        e = discord.Embed(title="✅ ACCESS STARTED", color=discord.Color.green())
        e.description = f"Hi, **{roblox_username}**. Our bot account has **added** you."
        e.add_field(name="Account", value=bot_username, inline=False)
        e.add_field(name="Profile", value=roblox_username, inline=False)
        e.add_field(name="Added for", value=f"`{time_str}`", inline=False)
        e.add_field(name="Expires", value=f"<t:{end_time}:R>", inline=False)
        e.add_field(name="Pauses left", value=f"`{pauses}`" if pauses > 0 else "`0`", inline=False)
        e.add_field(name="Run by", value=ctx.author.mention, inline=False)
        await ctx.send(embed=e)
        await _move_channel(ctx.channel, f"{slot}-{roblox_username.lower()}-active", CATEGORY_ACTIVE)
        _start_timer(key, roblox_username, user_id, ctx.channel.id)

    @commands.command()
    async def remove(self, ctx, roblox_username: str):
        await ctx.send(embed=_embed("🔍 Looking them up...", f"Searching for **{roblox_username}** real quick.", discord.Color.blue()))

        user_id = await roblox.get_user_id(roblox_username)
        if not user_id:
            await ctx.send(embed=_embed("❌ Couldn't find them", f"Couldn't find **{roblox_username}** on Roblox.", discord.Color.red()))
            return

        removed = await roblox.remove_friend(user_id)
        if removed:
            key = roblox_username.lower()
            if key in _tasks and not _tasks[key].done():
                _tasks[key].cancel()
            _tasks.pop(key, None)
            data.timers.pop(key, None)
            data.save_timers()
            await ctx.send(embed=_embed("✅ Done!", f"**{roblox_username}** has been removed.", discord.Color.green()))
        else:
            await ctx.send(embed=_embed("🤔 Couldn't remove them", f"**{roblox_username}** might not be on the friend list anymore.", discord.Color.yellow()))

    @commands.command()
    async def pause(self, ctx, roblox_username: str):
        key = roblox_username.lower()
        if key not in data.timers:
            await ctx.send(embed=_embed("❌ No active session", f"**{roblox_username}** doesn't have a timer running.", discord.Color.red()))
            return
        if data.timers[key]["paused"]:
            await ctx.send(embed=_embed("⚠️ Already paused", f"**{roblox_username}** is already on pause.", discord.Color.yellow()))
            return
        if data.timers[key]["pauses_left"] <= 0:
            await ctx.send(embed=_embed("❌ No pauses left", f"**{roblox_username}** has used up all their pauses.", discord.Color.red()))
            return

        user_id = data.timers[key]["user_id"]
        removed = await roblox.remove_friend(user_id)
        if removed:
            data.timers[key]["paused"] = True
            data.timers[key]["pauses_left"] -= 1
            data.timers[key]["remaining"] = max(0, data.timers[key]["end_time"] - int(time.time()))
            data.save_timers()
            await ctx.send(embed=_embed("⏸️ Paused!", f"**{roblox_username}** has been removed and their timer is on hold.\nPauses left: `{data.timers[key]['pauses_left']}`", discord.Color.orange()))
            await _move_channel(ctx.channel, f"{_detect_slot(ctx.channel.name)}-{roblox_username.lower()}-paused", CATEGORY_PAUSED)
        else:
            await ctx.send(embed=_embed("🤔 Couldn't pause them", f"Something went wrong removing **{roblox_username}**.", discord.Color.yellow()))

    @commands.command()
    async def resume(self, ctx, roblox_username: str):
        key = roblox_username.lower()
        if key not in data.timers:
            await ctx.send(embed=_embed("❌ No active session", f"**{roblox_username}** doesn't have a timer running.", discord.Color.red()))
            return
        if not data.timers[key]["paused"]:
            await ctx.send(embed=_embed("⚠️ They're not paused", f"**{roblox_username}** isn't paused right now.", discord.Color.yellow()))
            return

        user_id = data.timers[key]["user_id"]
        success = await roblox.send_friend_request(user_id)
        if success:
            remaining = data.timers[key].get("remaining", 0)
            end_time = int(time.time()) + remaining
            data.timers[key]["paused"] = False
            data.timers[key]["end_time"] = end_time
            data.save_timers()
            _start_timer(key, roblox_username, user_id, ctx.channel.id)
            await ctx.send(embed=_embed("▶️ They're back!", f"Re-added **{roblox_username}** and their timer is running again.\nRemoving <t:{end_time}:R>.\nPauses left: `{data.timers[key]['pauses_left']}`", discord.Color.green()))
            await _move_channel(ctx.channel, f"{_detect_slot(ctx.channel.name)}-{roblox_username.lower()}-active", CATEGORY_ACTIVE)
        else:
            await ctx.send(embed=_embed("❌ Couldn't re-add them", f"Something went wrong sending the friend request to **{roblox_username}**.", discord.Color.red()))

    @commands.command(name="set")
    async def set_timer(self, ctx, roblox_username: str, time_str: str):
        key = roblox_username.lower()
        if key not in data.timers:
            await ctx.send(embed=_embed("❌ No active session", f"**{roblox_username}** doesn't have a timer running.", discord.Color.red()))
            return

        seconds = parse_time(time_str)
        if seconds is None:
            await ctx.send(embed=_embed("❌ That time doesn't look right", "Try `10s`, `5m`, or `2h`.", discord.Color.red()))
            return

        end_time = int(time.time()) + seconds
        new_pauses = _pauses_for(seconds)
        data.timers[key]["seconds"] = seconds
        data.timers[key]["time_str"] = time_str
        data.timers[key]["end_time"] = end_time
        data.timers[key]["pauses_left"] = data.timers[key]["pauses_left"] + new_pauses
        data.save_timers()

        user_id = data.timers[key]["user_id"]
        _start_timer(key, roblox_username, user_id, ctx.channel.id)

        await ctx.send(embed=_embed("⏱️ Timer updated!", f"**{roblox_username}**'s timer changed to `{time_str}`.\nRemoving <t:{end_time}:R>.\nPauses added: `{new_pauses}` | Total: `{data.timers[key]['pauses_left']}`", discord.Color.green()))

    @commands.command()
    async def extend(self, ctx, roblox_username: str, time_str: str):
        key = roblox_username.lower()
        if key not in data.timers:
            await ctx.send(embed=_embed("❌ No active session", f"**{roblox_username}** doesn't have a timer running.", discord.Color.red()))
            return

        seconds = parse_time(time_str)
        if seconds is None:
            await ctx.send(embed=_embed("❌ That time doesn't look right", "Try `10s`, `5m`, or `2h`.", discord.Color.red()))
            return

        new_pauses = _pauses_for(seconds)
        data.timers[key]["seconds"] += seconds
        data.timers[key]["end_time"] = int(time.time()) + data.timers[key]["seconds"]
        data.timers[key]["pauses_left"] += new_pauses
        end_time = data.timers[key]["end_time"]
        data.save_timers()

        user_id = data.timers[key]["user_id"]
        _start_timer(key, roblox_username, user_id, ctx.channel.id)

        await ctx.send(embed=_embed("⏱️ Extra time added!", f"**{roblox_username}** got `{time_str}` more.\nRemoving <t:{end_time}:R>.\nPauses added: `{new_pauses}` | Total: `{data.timers[key]['pauses_left']}`", discord.Color.green()))

    @commands.command()
    async def addpause(self, ctx, roblox_username: str, amount: int = 1):
        key = roblox_username.lower()
        if key not in data.timers:
            await ctx.send(embed=_embed("❌ No active session", f"**{roblox_username}** doesn't have a timer running.", discord.Color.red()))
            return

        data.timers[key]["pauses_left"] += amount
        data.save_timers()
        await ctx.send(embed=_embed("➕ Pauses added!", f"Added `{amount}` pause(s) to **{roblox_username}**.\nThey now have `{data.timers[key]['pauses_left']}` pause(s) left.", discord.Color.green()))

    @commands.command()
    async def status(self, ctx, roblox_username: str):
        key = roblox_username.lower()
        if key not in data.timers:
            await ctx.send(embed=_embed("❌ No active session", f"**{roblox_username}** doesn't have a timer running.", discord.Color.red()))
            return

        entry = data.timers[key]
        state = "⏸️ On pause" if entry["paused"] else "▶️ Active"
        end_time = entry.get("end_time")
        timestamp = f"<t:{end_time}:R>" if end_time else "N/A"
        await ctx.send(embed=_embed(f"📊 {roblox_username}'s Session", f"**Status:** {state}\n**Getting removed:** {timestamp}\n**Pauses left:** `{entry['pauses_left']}`", discord.Color.blue()))

    @commands.command(name="list")
    async def list_timers(self, ctx):
        if not data.timers:
            await ctx.send(embed=_embed("📋 Nobody's in right now", "No active sessions at the moment.", discord.Color.blue()))
            return

        e = discord.Embed(title="📋 Who's currently in", color=discord.Color.blue())
        for key, entry in data.timers.items():
            state = "⏸️ Paused" if entry["paused"] else "▶️ Active"
            end_time = entry.get("end_time")
            timestamp = f"<t:{end_time}:R>" if end_time else "N/A"
            e.add_field(name=key, value=f"{state} | Leaving {timestamp} | Pauses left: `{entry['pauses_left']}`", inline=False)
        await ctx.send(embed=e)

    @commands.command()
    async def block(self, ctx, roblox_username: str):
        await ctx.send(embed=_embed("🔍 Looking them up...", f"Searching for **{roblox_username}** on Roblox.", discord.Color.blue()))

        user_id = await roblox.get_user_id(roblox_username)
        if not user_id:
            await ctx.send(embed=_embed("❌ Couldn't find them", f"Couldn't find **{roblox_username}** on Roblox.", discord.Color.red()))
            return

        blocked = await roblox.block(user_id)
        if not blocked:
            await ctx.send(embed=_embed("❌ Block failed", f"Couldn't block **{roblox_username}**. The cookie might be expired.", discord.Color.red()))
            return

        key = roblox_username.lower()
        had_session = key in data.timers
        if had_session:
            if key in _tasks and not _tasks[key].done():
                _tasks[key].cancel()
            _tasks.pop(key, None)
            data.timers.pop(key, None)
            data.save_timers()

        desc = f"**{roblox_username}** has been blocked on Roblox."
        if had_session:
            desc += " Their active session was also cleared."
        await ctx.send(embed=_embed("🚫 Blocked!", desc, discord.Color.red()))

    @commands.command()
    async def unblock(self, ctx, roblox_username: str):
        await ctx.send(embed=_embed("🔍 Looking them up...", f"Searching for **{roblox_username}** on Roblox.", discord.Color.blue()))

        user_id = await roblox.get_user_id(roblox_username)
        if not user_id:
            await ctx.send(embed=_embed("❌ Couldn't find them", f"Couldn't find **{roblox_username}** on Roblox.", discord.Color.red()))
            return

        unblocked = await roblox.unblock(user_id)
        if unblocked:
            await ctx.send(embed=_embed("✅ Unblocked!", f"**{roblox_username}** has been unblocked on Roblox.", discord.Color.green()))
        else:
            await ctx.send(embed=_embed("❌ Unblock failed", f"Couldn't unblock **{roblox_username}**. They may not be blocked.", discord.Color.red()))

    @commands.Cog.listener()
    async def on_ready(self):
        now = int(time.time())
        expired_keys = []

        for key, entry in list(data.timers.items()):
            if entry.get("paused"):
                continue
            if now >= entry["end_time"]:
                expired_keys.append(key)
            else:
                channel = self.bot.get_channel(entry.get("channel_id"))
                if channel:
                    username = entry.get("username", key)
                    _start_timer(key, username, entry["user_id"], entry["channel_id"])

        for key in expired_keys:
            entry = data.timers[key]
            username = entry.get("username", key)
            await roblox.remove_friend(entry["user_id"])
            channel = self.bot.get_channel(entry.get("channel_id"))
            if channel:
                e = discord.Embed(title="👋 Session Ended (Bot Was Offline)", color=discord.Color.red())
                e.description = f"**{username}**'s timer ran out while the bot was offline."
                e.add_field(name="What happened", value="Removed from the friend list ✅", inline=False)
                await channel.send(embed=e)
                await _move_channel(channel, f"{_detect_slot(channel.name)}-{username.lower()}-completed", CATEGORY_COMPLETED)
            data.timers.pop(key, None)

        if expired_keys:
            data.save_timers()

    @commands.command()
    async def clearall(self, ctx):
        if not data.timers:
            await ctx.send(embed=_embed("⚠️ Nothing to clear", "There's nobody in right now.", discord.Color.yellow()))
            return

        count = len(data.timers)
        for k, entry in list(data.timers.items()):
            if k in _tasks and not _tasks[k].done():
                _tasks[k].cancel()
            _tasks.pop(k, None)
            await roblox.remove_friend(entry["user_id"])
        data.timers.clear()
        data.save_timers()
        await ctx.send(embed=_embed("🗑️ Cleared everyone out", f"Removed `{count}` people and cleared all their timers.", discord.Color.red()))
