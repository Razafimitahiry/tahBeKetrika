# core/telegram_client.py
from telethon import TelegramClient, sync
from telethon.tl.functions.messages import GetHistoryRequest
from telethon.errors import SessionPasswordNeededError, PhoneNumberInvalidError, PhoneNumberBannedError
import sqlite3, os, sys, time
from core import shared, state_manager
from core.utils import clear
from core import post_story_manager

peer = "SmmKingdomTasksBot"
api_id = 2040
api_hash = "b18441a1ff607e10a989891a5462e627"


def user():
    return shared.user_agent_generator()


# ✅ Fonction sécurisée pour créer le client Telethon sans planter
def safe_telegram_client(session_path, api_id, api_hash):
    try:
        # S'assurer que le dossier de sessions existe
        session_dir = os.path.dirname(session_path)
        if session_dir and not os.path.exists(session_dir):
            os.makedirs(session_dir, exist_ok=True)

        # Si le fichier de session existe mais est vide → on le supprime
        if os.path.exists(session_path) and os.path.getsize(session_path) == 0:
            print(f"[⚠] Session vide détectée, suppression et recréation...")
            os.remove(session_path)

        # Création normale du client
        client = TelegramClient(session_path, api_id, api_hash,
                                device_model="Redmi Note 8 Pro",
                                app_version="5.1.7 x64",
                                system_version="Android 11",
                                lang_code="us",
                                system_lang_code="en-US")
        return client

    except sqlite3.OperationalError as e:
        print(f"[💥] Erreur SQLite détectée ({e}), suppression et recréation de la session...")
        try:
            if os.path.exists(session_path):
                os.remove(session_path)
        except:
            pass
        # Recréer une session propre
        return TelegramClient(session_path, api_id, api_hash)
    except Exception as e:
        print(f"[❌] Erreur inattendue lors de la création du client : {e}")
        sys.exit(1)


def telegram(phone, return_data=False):
    global shared
    session_path = f"{shared.SESSION_FOLDER}/{phone}"

    client = safe_telegram_client(session_path, api_id, api_hash)

    shared.clien.append(client)

    try:
        client.connect()
    except sqlite3.OperationalError as e:
        if "database is locked" in str(e):
            print(f"{shared.R}La base de données de session est verrouillée.{shared.S}")
            print(f"{shared.J}Cela peut se produire si le script a été mal arrêté. "
                  f"Essayez de supprimer le dossier 'sessions' et réessayez.{shared.S}")
            time.sleep(5)
            sys.exit(1)
        else:
            print(f"{shared.R}Erreur de connexion Telethon: {e}{shared.S}")
            sys.exit(1)
    except Exception as e:
        print(f"{shared.R}Une erreur inattendue est survenue: {e}{shared.S}")
        sys.exit(1)

    if not client.is_user_authorized():
        try:
            client.send_code_request(phone=phone)
            clear()
            if os.path.exists("number.txt"):
                with open("number.txt", "r") as f:
                    number = f.read().strip()
            else:
                number = "Inconnu"
            print(f"[*] Votre numéro : {number}")
            code = input("[?] Entrez le code reçu : ")
            client.sign_in(phone=phone, code=code)
            clear()
        except PhoneNumberBannedError:
            clear()
            print(f"{shared.r}[!] Le numéro de téléphone {phone} a été banni par Telegram.{shared.S}")
            print(f"{shared.J}[-] Veuillez utiliser un autre numéro.{shared.S}")
            try:
                os.remove("number.txt")
            except OSError:
                pass
            time.sleep(4)
            return
        except PhoneNumberInvalidError:
            clear()
            print(f"{shared.r}[!] Le numéro de téléphone {phone} est invalide.{shared.S}")
            print(f"{shared.J}[-] Veuillez vérifier le numéro et réessayer.{shared.S}")
            try:
                os.remove("number.txt")
            except OSError:
                pass
            time.sleep(4)
            return
        except SessionPasswordNeededError:
            pw2fa = input("[?] Entrez le mot de passe (2FA) : ")
            client.sign_in(phone=phone, password=pw2fa)

    me = client.get_me()
    if not return_data:
        print(f"[√] Compte : {me.first_name} {getattr(me, 'last_name', '')}")
        print("═════════════════════════════════════════")


def _get_bot_history(client, limit=10):
    channel_entity = client.get_entity("@SmmKingdomTasksBot")
    posts = client(GetHistoryRequest(peer=channel_entity, limit=limit,
                                     offset_date=None, offset_id=0, max_id=0, min_id=0,
                                     add_offset=0, hash=0))
    return posts


def managers():
    client = shared.clien[0]
    posts = _get_bot_history(client, limit=10)
    for p in range(10):
        message = posts.messages[p].message
        if "Thank you" in message:
            continue
        elif "Instagram :" in message:
            return message
        elif "WAS NOT rewarded" in message:
            continue
        elif "is not approved" in message:
            continue
        elif "Account was passed" in message:
            continue
        elif "on review now" in message:
            continue
        else:
            continue


def message():
    client = shared.clien[0]
    posts = _get_bot_history(client, limit=10)
    for p in range(10):
        message = posts.messages[p].message
        if "Thank you" in message:
            continue
        elif "Here is a" in message:
            continue
        elif "WAS NOT rewarded" in message:
            continue
        elif "is not approved" in message:
            continue
        elif "Account was passed" in message:
            continue
        else:
            return message


def coms1():
    client = shared.clien[0]
    posts = _get_bot_history(client, limit=10)
    for p in range(10):
        message = posts.messages[p].message
        if "Thank you" in message:
            continue
        elif "the comment" in message:
            return message
        else:
            continue


def coms(user):
    client = shared.clien[0]
    posts = _get_bot_history(client, limit=10)
    for p in range(10):
        message = posts.messages[p].message
        if "Thank you" in message:
            continue
        elif "▪️ Action :" in message:
            continue
        elif "Here is a" in message:
            continue
        elif user in message:
            continue
        elif "Completed" in message:
            continue
        elif "======" in message:
            continue
        else:
            return message


def insta():
    client = shared.clien[0]
    posts = _get_bot_history(client, limit=10)
    for p in range(10):
        message = posts.messages[p].message

        # 🔍 Détection automatique d'une demande spéciale "New post / New story"
        if "New post is required" in message or "New story is required" in message:
            print(f"{shared.V}📩 Nouvelle demande de post/story détectée depuis Telegram...{shared.S}")
            post_story_manager.handle_post_story_request(message)
            continue  # passe au message suivant

        # --- Comportement normal du bot Telegram ---
        if "Thank you" in message:
            continue
        elif "Here is a" in message:
            continue
        elif "Please give us" in message:
            return message
        elif "Please choose" in message:
            return message
        elif "⚠️Please do it" in message:
            return message
        elif "======" in message:
            return message
        elif "Instagram" in message:
            return message
        else:
            continue
    return "Instagram"