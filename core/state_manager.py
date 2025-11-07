# core/state_manager.py
import os, json, time
from core import shared

def load_action_state():
    if os.path.exists(shared.ACTION_STATE_FILE):
        with open(shared.ACTION_STATE_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_action_state(state):
    with open(shared.ACTION_STATE_FILE, 'w') as f:
        json.dump(state, f)

def load_daily_state():
    if os.path.exists(shared.DAILY_STATE_FILE):
        with open(shared.DAILY_STATE_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_daily_state(state):
    with open(shared.DAILY_STATE_FILE, 'w') as f:
        json.dump(state, f)

def load_on_hold_action():
    if os.path.exists(shared.ON_HOLD_ACTION_FILE):
        with open(shared.ON_HOLD_ACTION_FILE, 'r') as f:
            return json.load(f)
    return {a: [] for a in shared.ACTION_TYPES}

def save_on_hold_action(state):
    with open(shared.ON_HOLD_ACTION_FILE, 'w') as f:
        json.dump(state, f)

def load_on_hold_accounts():
    global_on_hold = shared.accounts_with_no_tasks
    if os.path.exists(shared.ON_HOLD_FILE):
        with open(shared.ON_HOLD_FILE, 'r') as f:
            shared.accounts_with_no_tasks[:] = [line.strip() for line in f.readlines() if line.strip()]
    else:
        shared.accounts_with_no_tasks[:] = []
    return shared.accounts_with_no_tasks

def save_on_hold_accounts():
    with open(shared.ON_HOLD_FILE, 'w') as f:
        for user in shared.accounts_with_no_tasks:
            f.write(user + '\n')
