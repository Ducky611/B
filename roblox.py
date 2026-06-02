import aiohttp
from config import ROBLOSECURITY, RBXEVENTTRACKER

HEADERS = {"Cookie": f".ROBLOSECURITY={ROBLOSECURITY}"}

async def _get_csrf(session):
    try:
        async with session.post("https://auth.roblox.com/v2/logout", headers=HEADERS) as r:
            return r.headers.get("x-csrf-token", "")
    except Exception:
        return ""

async def get_user_id(username_or_id):
    if str(username_or_id).isdigit():
        return int(username_or_id)
    try:
        async with aiohttp.ClientSession() as session:
            payload = {"usernames": [username_or_id], "excludeBannedUsers": False}
            async with session.post("https://users.roblox.com/v1/usernames/users", json=payload) as r:
                data = await r.json()
                users = data.get("data", [])
                return users[0]["id"] if users else None
    except Exception:
        return None

async def get_bot_username():
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://users.roblox.com/v1/users/authenticated", headers=HEADERS) as r:
                data = await r.json()
                return data.get("name", "Unknown")
    except Exception:
        return "Unknown"

async def get_user_info(user_id):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"https://users.roblox.com/v1/users/{user_id}") as r:
                return await r.json()
    except Exception:
        return {}

async def get_presence(user_id):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://presence.roblox.com/v1/presence/users",
                headers=HEADERS,
                json={"userIds": [user_id]}
            ) as r:
                data = await r.json()
                return data.get("userPresences", [{}])[0]
    except Exception:
        return {}

async def send_friend_request(user_id):
    try:
        async with aiohttp.ClientSession() as session:
            csrf = await _get_csrf(session)
            headers = {**HEADERS, "X-CSRF-TOKEN": csrf}
            async with session.post(
                f"https://friends.roblox.com/v1/users/{user_id}/request-friendship",
                headers=headers
            ) as r:
                print(f"[friend_request] user={user_id} status={r.status}")
                return r.status == 200
    except Exception as e:
        print(f"[friend_request] error: {e}")
        return False

async def remove_friend(user_id):
    import asyncio
    try:
        print(f"[remove_friend] user={user_id} — blocking...")
        blocked = await block(user_id)
        if not blocked:
            print(f"[remove_friend] user={user_id} — block failed")
            return False
        await asyncio.sleep(1)
        print(f"[remove_friend] user={user_id} — unblocking...")
        unblocked = await unblock(user_id)
        if not unblocked:
            print(f"[remove_friend] user={user_id} — unblock failed")
            return False
        print(f"[remove_friend] user={user_id} — done")
        return True
    except Exception as e:
        print(f"[remove_friend] error: {e}")
        return False

async def unblock(user_id):
    try:
        async with aiohttp.ClientSession() as session:
            csrf = await _get_csrf(session)
            headers = {
                "Cookie": f".ROBLOSECURITY={ROBLOSECURITY}; RBXEventTrackerV2={RBXEVENTTRACKER}",
                "X-CSRF-TOKEN": csrf,
                "Content-Type": "application/json"
            }
            async with session.post(
                f"https://apis.roblox.com/user-blocking-api/v1/users/{user_id}/unblock-user",
                headers=headers,
                json={}
            ) as r:
                body = await r.text()
                print(f"[unblock] user={user_id} status={r.status} body={body}")
                return r.status in (200, 204)
    except Exception as e:
        print(f"[unblock] error: {e}")
        return False

async def block(user_id):
    try:
        async with aiohttp.ClientSession() as session:
            csrf = await _get_csrf(session)
            headers = {
                "Cookie": f".ROBLOSECURITY={ROBLOSECURITY}; RBXEventTrackerV2={RBXEVENTTRACKER}",
                "X-CSRF-TOKEN": csrf,
                "Content-Type": "application/json"
            }
            async with session.post(
                f"https://apis.roblox.com/user-blocking-api/v1/users/{user_id}/block-user",
                headers=headers,
                json={}
            ) as r:
                body = await r.text()
                print(f"[block] user={user_id} status={r.status} body={body}")
                return r.status in (200, 204)
    except Exception as e:
        print(f"[block] error: {e}")
        return False