# core/utils.py
from core import shared

import os, time

def clear():
    os.system('cls' if os.name == 'nt' else 'clear')
    print(shared.logo)
