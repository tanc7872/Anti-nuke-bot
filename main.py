import discord
from discord.ext import commands
import time
from collections import defaultdict
from keep_alive import keep_alive
 
import os # NEU: Erlaubt dem Bot, in den geheimen Tresor zu schauen
 
# --- INTENTS AKTIVIEREN ---
intents = discord.Intents.default()
intents.moderation = True
intents.members = True
intents.message_content = True
 
bot = commands.Bot(command_prefix="!", intents=intents)
 
# --- ANTI-NUKE EINSTELLUNGEN ---
TIME_FRAME = 10         
BAN_LIMIT = 3           
CHANNEL_LIMIT = 3       
SPAM_LIMIT = 5          
 
# --- SPEICHER ---
ban_logs = defaultdict(list)
channel_logs = defaultdict(list)
spam_logs = defaultdict(list)
 
@bot.event
async def on_ready():
    print(f'🛡️ {bot.user} ist online und überwacht den Server!')
 
# ==========================================
# 1. ANTI-MASSEN-BAN
# ==========================================
@bot.event
async def on_member_ban(guild, user):
    async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.ban):
        if entry.target.id == user.id:
            admin_id = entry.user.id
            if admin_id == bot.user.id: return
            
            now = time.time()
            ban_logs[admin_id] = [t for t in ban_logs[admin_id] if now - t < TIME_FRAME]
            ban_logs[admin_id].append(now)
 
            if len(ban_logs[admin_id]) > BAN_LIMIT:
                try:
                    admin = guild.get_member(admin_id)
                    if admin:
                        await admin.ban(reason="ANTI-NUKE: Massen-Bans erkannt.")
                        print(f"🚨 {admin.name} wurde gebannt!")
                except discord.Forbidden:
                    pass
 
# ==========================================
# 2. ANTI-CHANNEL-NUKE
# ==========================================
@bot.event
async def on_guild_channel_delete(channel):
    guild = channel.guild
    async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.channel_delete):
        if entry.target.id == channel.id:
            admin_id = entry.user.id
            if admin_id == bot.user.id: return
 
            now = time.time()
            channel_logs[admin_id] = [t for t in channel_logs[admin_id] if now - t < TIME_FRAME]
            channel_logs[admin_id].append(now)
 
            if len(channel_logs[admin_id]) > CHANNEL_LIMIT:
                try:
                    admin = guild.get_member(admin_id)
                    if admin:
                        await admin.ban(reason="ANTI-NUKE: Massenhaft Kanäle gelöscht.")
                        print(f"🚨 {admin.name} wurde gebannt!")
                except discord.Forbidden:
                    pass
 
# ==========================================
# 3. ANTI-BOT-JOIN
# ==========================================
@bot.event
async def on_member_join(member):
    if member.bot:
        guild = member.guild
        async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.bot_add):
            if entry.target.id == member.id:
                admin_id = entry.user.id
                admin = guild.get_member(admin_id)
                try:
                    await member.kick(reason="ANTI-NUKE: Unerlaubter Bot.")
                    if admin and admin_id != guild.owner_id:
                        await admin.ban(reason="ANTI-NUKE: Bot eingeladen.")
                except discord.Forbidden:
                    pass
 
# ==========================================
# 4. ANTI-NACHRICHTEN-SPAM
# ==========================================
@bot.event
async def on_message(message):
    if message.author.bot: return
    
    user_id = message.author.id
    now = time.time()
    
    spam_logs[user_id] = [t for t in spam_logs[user_id] if now - t < 5]
    spam_logs[user_id].append(now)
    
    if len(spam_logs[user_id]) > SPAM_LIMIT:
        try:
            await message.channel.send(f"⚠️ {message.author.mention}, hör auf zu spammen!", delete_after=5)
            await message.author.kick(reason="ANTI-SPAM")
            spam_logs[user_id] = []
        except discord.Forbidden:
            pass
 
    await bot.process_commands(message)
 
# ==========================================
# START-BEREICH
# ==========================================
 
keep_alive()
 
# NEU: Startet den Bot und zieht sich den Token sicher aus dem Tresor
bot.run(os.getenv('DISCORD_TOKEN'))
