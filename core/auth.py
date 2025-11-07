# core/auth.py
import requests, os, json, uuid, hashlib, time
from datetime import datetime
from core import shared
from core.utils import clear

SERVER_URL = "https://tahbeketrika.pythonanywhere.com/"
API_KEY_FILE = "api_key.json"
SESSION_FILE = "session_id.txt"

def get_device_id():
    try:
        raw_id = f"{__import__('platform').node()}-{uuid.getnode()}"
        device_id = hashlib.sha256(raw_id.encode()).hexdigest()[:20]
        return device_id
    except Exception:
        return "unknown_device"

def update_days_left(expires_at: str):
    try:
        if not expires_at:
            shared.DAYS_LEFT = None
            return

        exp_date = datetime.fromisoformat(expires_at)
        now = datetime.utcnow()
        diff = exp_date - now
        shared.DAYS_LEFT = diff.days

    except Exception as e:
        print(f"⚠️ Erreur lors du calcul de la date d'expiration : {e}")
        shared.DAYS_LEFT = None

def get_days_left_str():
    if shared.DAYS_LEFT is None:
        return "\033[1;92mAbonnement actif\033[0m"
    elif shared.DAYS_LEFT < 0:
        return "\033[1;91m[EXPIRE]\033[0m"
    elif shared.DAYS_LEFT == 0:
        return "\033[1;93mExpire aujourd'hui\033[0m"
    else:
        return f"\033[1;93m{shared.DAYS_LEFT} jour(s) restant(s)\033[0m"

def get_or_create_session_id():
    if os.path.exists(SESSION_FILE):
        try:
            with open(SESSION_FILE, "r") as f:
                return f.read().strip()
        except:
            pass
    session_id = str(uuid.uuid4())
    with open(SESSION_FILE, "w") as f:
        f.write(session_id)
    return session_id

def clear_credentials():
    if os.path.exists(API_KEY_FILE):
        os.remove(API_KEY_FILE)
    if os.path.exists(SESSION_FILE):
        os.remove(SESSION_FILE)

def verify_with_server(api_key, session_id, device_id):
    try:
        payload = {
            "api_key": api_key,
            "session_id": session_id,
            "device_id": device_id
        }
        response = requests.post(f"{SERVER_URL}/api/verify", json=payload, timeout=10)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"{shared.R}❌ Erreur serveur: {response.status_code}{shared.S}")
            return None
    except requests.exceptions.Timeout:
        print(f"{shared.R}❌ Timeout - Serveur non accessible{shared.S}")
        return None
    except requests.exceptions.ConnectionError:
        print(f"{shared.R}❌ Impossible de se connecter au serveur{shared.S}")
        return None
    except Exception as e:
        print(f"{shared.R}❌ Erreur de connexion: {e}{shared.S}")
        return None

def get_user_credentials():
    print(f"\n{shared.o}═════════════════════════════════════════".replace("o", shared.o))
    print(f"{shared.V}🔐 AUTHENTIFICATION REQUISE")
    print(f"{shared.o}═════════════════════════════════════════{shared.S}".replace("o", shared.o))
    
    username = input(f"{shared.o}👤 Nom d'utilisateur : {shared.vi}").strip()
    api_key = input(f"{shared.o}🔑 Clé API : {shared.vi}").strip()
    
    if not username or not api_key:
        print(f"{shared.R}❌ Les deux champs sont obligatoires{shared.S}")
        return None, None
    
    return username, api_key

def save_credentials(username, api_key, session_id, device_id):
    credentials = {
        "username": username,
        "api_key": api_key,
        "session_id": session_id,
        "device_id": device_id,
        "verified_at": datetime.now().isoformat()
    }
    with open(API_KEY_FILE, "w") as f:
        json.dump(credentials, f)

def load_credentials():
    if os.path.exists(API_KEY_FILE):
        try:
            with open(API_KEY_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, KeyError):
            print(f"{shared.R}❌ Fichier de licence corrompu{shared.S}")
            clear_credentials()
    return None

def authenticate_user():
    global shared
    credentials = load_credentials()
    if credentials:
        api_key = credentials.get("api_key")
        session_id = credentials.get("session_id", get_or_create_session_id())
        device_id = credentials.get("device_id", get_device_id())
        result = verify_with_server(api_key, session_id, device_id)
        if result and result.get("access"):
            username = result.get("username", credentials.get("username"))
            save_credentials(username, api_key, session_id, device_id)
            if "jours_restants" in result:
                shared.DAYS_LEFT = result["jours_restants"]
            elif "expires_at" in result:
                update_days_left(result["expires_at"])
            print(f"\n{shared.V}✅ Authentification réussie !{shared.S}")
            print(f"{shared.B}👤 Utilisateur : {shared.vi}{username}{shared.S}")
            print(f"{shared.B}📅 Statut : {get_days_left_str()}{shared.S}")
            return True

    clear_credentials()
    for attempt in range(3):
        print(f"\n{shared.o}🎯 Tentative {attempt + 1}/3{shared.S}")
        username, api_key = get_user_credentials()
        if not username or not api_key:
            continue
        session_id = get_or_create_session_id()
        device_id = get_device_id()
        result = verify_with_server(api_key, session_id, device_id)
        if result and result.get("access"):
            save_credentials(username, api_key, session_id, device_id)
            if "jours_restants" in result:
                shared.DAYS_LEFT = result["jours_restants"]
            elif "expires_at" in result:
                update_days_left(result["expires_at"])
            print(f"\n{shared.V}✅ Authentification réussie !{shared.S}")
            print(f"{shared.B}👤 Utilisateur : {shared.vi}{username}{shared.S}")
            print(f"{shared.B}📅 Statut : {get_days_left_str()}{shared.S}")
            return True
        else:
            reason = result.get("reason", "accès refusé") if result else "erreur connexion"
            error_messages = {
                "licence_invalide": f"{shared.R}❌ Clé API invalide{shared.S}",
                "licence_expiree": f"{shared.R}❌ Licence expirée{shared.S}",
                "licence_desactivee": f"{shared.R}❌ Licence désactivée{shared.S}",
                "licence_utilisee_ailleurs": f"{shared.R}❌ Licence utilisée sur un autre appareil{shared.S}",
                "device_id_manquant": f"{shared.R}❌ Identifiant appareil manquant{shared.S}"
            }
            print(error_messages.get(reason, f"{shared.R}❌ Erreur: {reason}{shared.S}"))
            if attempt < 2:
                retry = input(f"\n{shared.J}🔄 Réessayer ? (o/N) : {shared.S}").strip().lower()
                if retry not in ['o', 'oui', 'y', 'yes']:
                    break

    print(f"\n{shared.R}🚫 Échec de l'authentification. Fermeture.{shared.S}")
    return False

def auto_check_license(interval_minutes=5):
    import threading, time
    def monitor():
        while True:
            try:
                credentials = load_credentials()
                if not credentials:
                    print(f"\n{shared.R}❌ Licence introuvable - Arrêt{shared.S}")
                    os._exit(1)
                result = verify_with_server(
                    credentials["api_key"],
                    credentials["session_id"],
                    credentials["device_id"]
                )
                if not result or not result.get("access"):
                    print(f"\n{shared.R}❌ Licence révoquée - Arrêt{shared.S}")
                    clear_credentials()
                    os._exit(1)
                if "jours_restants" in result:
                    shared.DAYS_LEFT = result["jours_restants"]
                elif "expires_at" in result:
                    update_days_left(result["expires_at"])
                if shared.DAYS_LEFT is not None and shared.DAYS_LEFT <= 0:
                    print(f"\n{shared.R}❌ Licence expirée - Arrêt{shared.S}")
                    clear_credentials()
                    os._exit(1)
            except Exception as e:
                print(f"{shared.J}⚠️ Erreur vérification licence: {e}{shared.S}")
            time.sleep(interval_minutes * 60)
    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()
