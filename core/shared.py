# core/shared.py
# Variables et constantes partagées entre modules

import os
import random
import time
from datetime import datetime
import hashlib
import uuid

# Couleurs et logo (identiques à l'original)
vi='\033[1;35m'
R='\033[1;91m'
V='\033[1;92m'
black="\033[1;30m"
J='\033[1;33m'
C='\033[1;96m'
B='\033[1;97m'
Bl='\033[1;34m'
o='\x1b[38;5;214m'   # Orange
O='\033[38;5;208m'
S='\033[0m'
c='\033[7;96m'
r='\033[7;91m'
v='\033[7;92m'
ro='\033[1;41m'
co='\033[1;46m'

logo=f"""
{o}═════════════════════════════════════════
{vi}┌────────────────────────────────┐
│   _     _     _     _     _    │
│  / \   / \   / \   / \   / \   │
│ ( T ) ( A ) ( H ) ( B ) ( E )  │
│  \_/   \_/   \_/   \_/   \_/   │
│                                │
│   _     _     _     _     _    │
│  / \   / \   / \   / \   / \   │
│ ( K ) ( E ) ( T ) ( R ) ( K )  │
│  \_/   \_/   \_/   \_/   \_/   │
│                                │
│                                │
└────────────────────────────────┘{V}2025
{o}═════════════════════════════════════════
{B}[{V}•{B}]{o}Développeur    {B}==  {vi}ketrika le développeur
{B}[{V}•{B}]{o}Version       {B}==  {vi}Payant 
{B}[{V}•{B}]{o}Tah         {B}==  {vi}Tah@Ketrika
{B}[{V}•{B}]{o}Bot Tah     {B}==  {vi}SmmKingdomTask {V}V{J}Turbo
{o}═════════════════════════════════════════"""

# Fichiers / dossier
BASE_DIR = os.path.join(os.path.dirname(__file__), "..", "SmmKingdomTask")
BASE_DIR = os.path.normpath(BASE_DIR)
if not os.path.exists(BASE_DIR):
    os.makedirs(BASE_DIR)

ON_HOLD_FILE = os.path.join(BASE_DIR, "on_hold_accounts.txt")

# Limits
ACTION_LIMITS = {
    'follow': 1000,
    'like': 4000,
    'comment': 1000,
    'story': 2000
}
DAILY_LIMITS = {
    'follow': 20000,
    'like': 50000,
    'comment': 20000,
    'story': 30000
}
ACTION_TYPES = ['follow', 'like', 'comment', 'story']
ACTION_STATE_FILE = os.path.join(BASE_DIR, 'action_state.json')
DAILY_STATE_FILE = os.path.join(BASE_DIR, 'daily_state.json')
ON_HOLD_ACTION_FILE = os.path.join(BASE_DIR, 'on_hold_action.json')

# Instagrapi session dir
IG_SESSION_DIR = os.path.join(BASE_DIR, "ig_sessions")
os.makedirs(IG_SESSION_DIR, exist_ok=True)

# Telegram session dir
SESSION_FOLDER = "sessions"

# Global shared lists/clients
clien = []  # telethon client list
accounts_with_no_tasks = []
rq = None  # requests session placeholder, set in modules if needed

# License globals
DAYS_LEFT = None
EXPIRES_AT = None

# Utility functions reused
def user_agent_generator():
    a=random.randint(30,999)
    b=random.randint(0,9)
    c=random.randint(0,9)
    d=random.randint(0,30)
    e=random.randint(10,99)
    f=random.randint(20,29)
    g=random.randint(300,500)
    i=random.randint(6,12)
    k=random.randint(1000000,10000000)
    j="".join(random.SystemRandom().choice("AZERTYUIOPQSDFGHJKLMWXCVBN") for _ in range(5))
    proc=random.choice(['qcom',f'mt{random.randint(6750,6790)}'])
    marque=random.choice(['TCL','TECNO','SAMSUNG','ITEL','VIVO','REDMI','MEIZU','HUAWEI','HONOR','ONE PLUS','REALME','SONY','POCO','DOCOMO','OPPO','NOKIA'])
    h=random.choice(['720x,1280','1080x1920','1920x2500'])
    en = random.choice(['en_US','en_GB','en_FR'])
    version=random.choice(['5.0','5.0.1','6.0.1','7.1','8.1.0','9','10','11','12','13','14'])
    ua=f"Instagram {a}.{b}.{c}.{d}.{e} Android ({f}/{version}; {g}dpi; {h}; {marque}; Note {i}; {j}; {proc}; {en}; {k})"
    return ua

def human_delay(min_sec=1, max_sec=3):
    delay = random.uniform(min_sec, max_sec)
    time.sleep(delay)

# 🔒 Verrou temporaire utilisé pendant la copie post/story
lock_post_story = False
