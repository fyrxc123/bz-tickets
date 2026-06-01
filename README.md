# 🎫 Bandz Ticket Bot

A fully-featured Discord ticket bot modelled after Ticket Tool, built with Python (discord.py). Supports dropdown ticket panels, HTML transcripts, staff stats, blacklisting, auto-close, and more.

---

## ✨ Features

| Feature | Details |
|---|---|
| 🎫 Ticket Panel | `/bzticket` — dropdown with custom ticket types |
| 📝 Questions | Each ticket type can ask up to 5 questions on open |
| 🔒 Auto-close | Closes ticket if user leaves server |
| ⏳ Inactivity | Warns after 3 days, closes after 4 days of silence |
| 📋 Transcripts | Full HTML transcripts auto-sent on close |
| 🚫 Blacklist | Per-user blacklist with reasons + log channel |
| 📊 Staff Stats | Live embed that auto-updates on every ticket close |
| 💾 Saves | `/bzsave` / `/bzload` for config snapshots |
| 🎨 Rebrand | Change panel name, color, and image |
| 👥 Add Users/Roles | `/add user` / `/add role` to ticket channels |
| 🔢 Max Tickets | Configurable per-type limit (default: 2) |
| 👋 Welcome Message | Custom message with `{user}` placeholder |
| 🏷️ Custom Emoji | Each ticket type has its own emoji in dropdown |

---

## 🚀 Quick Start

### 1. Create Your Discord Bot

1. Go to [discord.com/developers/applications](https://discord.com/developers/applications)
2. Click **New Application** → name it (e.g. "Bandz Tickets")
3. Go to **Bot** tab → click **Add Bot**
4. Under **Privileged Gateway Intents**, enable:
   - ✅ Server Members Intent
   - ✅ Message Content Intent
5. Copy your **Bot Token** (keep it secret!)
6. Go to **OAuth2 → URL Generator**
   - Scopes: `bot`, `applications.commands`
   - Permissions: `Administrator` (or at minimum: Manage Channels, Manage Roles, Send Messages, Read Message History, Embed Links, Attach Files)
7. Open the generated URL and invite the bot to your server

### 2. Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit - Bandz Ticket Bot"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

### 3. Deploy to Railway

1. Go to [railway.app](https://railway.app) and sign in with GitHub
2. Click **New Project → Deploy from GitHub repo**
3. Select your repository
4. Once deployed, go to **Variables** tab and add:
   ```
   DISCORD_TOKEN = your_bot_token_here
   ```
5. Railway will auto-detect `Procfile` and start the bot

> **Note:** Railway's free tier has limited hours. Upgrade to Hobby ($5/mo) for 24/7 uptime.

---

## ⚙️ Bot Configuration (In Discord)

Once the bot is online, run these commands in your server:

### Step 1: `/bzsetup`
Opens the setup panel with buttons:
- **⚙️ Basic Config** — Set category name, panel name, staff role IDs, transcript channel, stats channel
- **🎫 Add Ticket Type** — Add dropdown options (name, emoji, description, questions)
- **🚫 Blacklist Log Channel** — Where blacklist actions are logged
- **👋 Welcome Message** — Auto-sent when ticket opens (use `{user}` for mention)
- **🔢 Max Tickets Per User** — How many open tickets per type per user (default: 2)

### Step 2: `/bzticket`
Run this in the channel where you want the ticket panel. Posts the dropdown embed.

---

## 📜 Command Reference

### Ticket Commands
| Command | Description |
|---|---|
| `/close` | Close the current ticket (confirm button) |
| `/transcript` | Generate and download HTML transcript |
| `/add user:@user` | Add a user to the current ticket |
| `/add role:@role` | Add a role to the current ticket |

### Admin Commands
| Command | Description |
|---|---|
| `/bzsetup` | Full bot configuration panel |
| `/bzmanage` | Edit existing ticket types |
| `/bzmanage_delete name:X` | Delete a ticket type |
| `/bzticket` | Post the ticket panel |
| `/rebrand name: color: image:` | Rebrand the panel |
| `/blacklist user_id: reason:` | Blacklist a user (admin only) |
| `/unblacklist user_id:` | Remove blacklist |
| `/blacklistcheck user_id:` | Check if user is blacklisted |
| `/bzsave` | Save current config (generates ID like `bz-043f15`) |
| `/bzload save_id:` | Restore a saved config |
| `/bzstats` | View staff ticket close leaderboard |
| `/bzhelp` | List all commands |

---

## 📁 File Structure

```
bandz-ticket-bot/
├── bot.py               # Entry point
├── requirements.txt
├── Procfile             # Railway start command
├── railway.toml         # Railway config
├── runtime.txt          # Python version
├── .env.example         # Environment variable template
├── .gitignore
├── cogs/
│   ├── setup.py         # /bzsetup, /bzmanage
│   ├── tickets.py       # Panel, open, close, add, transcript
│   ├── moderation.py    # Blacklist commands
│   ├── transcript.py    # Transcript cog placeholder
│   ├── stats.py         # Staff stats embed
│   ├── saves.py         # /bzsave, /bzload
│   └── tasks.py         # Auto-close, inactivity checks
├── utils/
│   ├── db.py            # JSON data layer
│   ├── helpers.py       # Embeds, permission checks
│   └── transcript.py    # HTML transcript generator
└── data/                # Auto-created, gitignored
    ├── configs.json
    ├── tickets.json
    ├── blacklist.json
    ├── staff_stats.json
    ├── saves.json
    └── transcripts/
```

---

## 🔧 Environment Variables

| Variable | Required | Description |
|---|---|---|
| `DISCORD_TOKEN` | ✅ | Your bot's token from Discord Developer Portal |

---

## 📌 Important Notes

- **Data persistence on Railway:** The `data/` folder is created at runtime. For true persistence across redeploys, consider using Railway's Volume feature or a free database like PlanetScale/Supabase.
- **Slash command sync:** Commands may take up to 1 hour to appear globally. For instant sync during testing, add guild-specific sync (ask me for the code).
- **Moderation Role:** Role ID `1510746934502227979` is hardcoded as a staff role with access to all tickets.

---

## 🆘 Support

Open an issue on GitHub or contact your server admin.
