import json
import os
import asyncio
from typing import Any, Optional
import logging

log = logging.getLogger('BandzBot.DB')

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
os.makedirs(DATA_DIR, exist_ok=True)

def _path(filename: str) -> str:
    return os.path.join(DATA_DIR, filename)

def _load(filename: str) -> dict:
    p = _path(filename)
    if not os.path.exists(p):
        return {}
    try:
        with open(p, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        log.error(f'Error loading {filename}: {e}')
        return {}

def _save(filename: str, data: dict):
    p = _path(filename)
    try:
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        log.error(f'Error saving {filename}: {e}')

# ── Guild Config ──────────────────────────────────────────────────────────────

def get_guild_config(guild_id: int) -> dict:
    data = _load('configs.json')
    return data.get(str(guild_id), {})

def set_guild_config(guild_id: int, config: dict):
    data = _load('configs.json')
    data[str(guild_id)] = config
    _save('configs.json', data)

def update_guild_config(guild_id: int, key: str, value: Any):
    cfg = get_guild_config(guild_id)
    cfg[key] = value
    set_guild_config(guild_id, cfg)

# ── Ticket Types ──────────────────────────────────────────────────────────────

def get_ticket_types(guild_id: int) -> list:
    cfg = get_guild_config(guild_id)
    return cfg.get('ticket_types', [])

def set_ticket_types(guild_id: int, types: list):
    update_guild_config(guild_id, 'ticket_types', types)

# ── Open Tickets ──────────────────────────────────────────────────────────────

def get_all_tickets(guild_id: int) -> dict:
    data = _load('tickets.json')
    return data.get(str(guild_id), {})

def get_ticket(guild_id: int, channel_id: int) -> Optional[dict]:
    return get_all_tickets(guild_id).get(str(channel_id))

def save_ticket(guild_id: int, channel_id: int, ticket: dict):
    data = _load('tickets.json')
    gid = str(guild_id)
    if gid not in data:
        data[gid] = {}
    data[gid][str(channel_id)] = ticket
    _save('tickets.json', data)

def delete_ticket(guild_id: int, channel_id: int):
    data = _load('tickets.json')
    gid = str(guild_id)
    if gid in data and str(channel_id) in data[gid]:
        del data[gid][str(channel_id)]
        _save('tickets.json', data)

def get_user_open_tickets(guild_id: int, user_id: int, ticket_type: str = None) -> list:
    tickets = get_all_tickets(guild_id)
    result = []
    for ch_id, t in tickets.items():
        if t.get('user_id') == user_id and t.get('status') == 'open':
            if ticket_type is None or t.get('ticket_type') == ticket_type:
                result.append(t)
    return result

def get_next_ticket_number(guild_id: int) -> int:
    data = _load('ticket_counter.json')
    gid = str(guild_id)
    count = data.get(gid, 0) + 1
    data[gid] = count
    _save('ticket_counter.json', data)
    return count

# ── Blacklist ─────────────────────────────────────────────────────────────────

def get_blacklist(guild_id: int) -> dict:
    data = _load('blacklist.json')
    return data.get(str(guild_id), {})

def add_to_blacklist(guild_id: int, user_id: int, reason: str, moderator_id: int):
    data = _load('blacklist.json')
    gid = str(guild_id)
    if gid not in data:
        data[gid] = {}
    data[gid][str(user_id)] = {
        'reason': reason,
        'moderator_id': moderator_id,
        'timestamp': __import__('time').time()
    }
    _save('blacklist.json', data)

def remove_from_blacklist(guild_id: int, user_id: int):
    data = _load('blacklist.json')
    gid = str(guild_id)
    if gid in data and str(user_id) in data[gid]:
        del data[gid][str(user_id)]
        _save('blacklist.json', data)

def is_blacklisted(guild_id: int, user_id: int) -> Optional[dict]:
    bl = get_blacklist(guild_id)
    return bl.get(str(user_id))

# ── Staff Stats ───────────────────────────────────────────────────────────────

def get_staff_stats(guild_id: int) -> dict:
    data = _load('staff_stats.json')
    return data.get(str(guild_id), {})

def increment_staff_stat(guild_id: int, user_id: int):
    data = _load('staff_stats.json')
    gid = str(guild_id)
    uid = str(user_id)
    if gid not in data:
        data[gid] = {}
    data[gid][uid] = data[gid].get(uid, 0) + 1
    _save('staff_stats.json', data)

def get_stats_message_id(guild_id: int) -> Optional[int]:
    data = _load('stats_message.json')
    val = data.get(str(guild_id))
    return val

def set_stats_message_id(guild_id: int, message_id: int, channel_id: int):
    data = _load('stats_message.json')
    data[str(guild_id)] = {'message_id': message_id, 'channel_id': channel_id}
    _save('stats_message.json', data)

# ── Saves ─────────────────────────────────────────────────────────────────────

def create_save(save_id: str, config: dict):
    data = _load('saves.json')
    data[save_id] = config
    _save('saves.json', data)

def load_save(save_id: str) -> Optional[dict]:
    data = _load('saves.json')
    return data.get(save_id)
