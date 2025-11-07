# core/instagram_client.py
import os, json, time, random, uuid
from instagrapi import Client
from core import shared
from core.state_manager import load_on_hold_accounts, save_on_hold_accounts

def ig_connect(username, password=None, readonly=False):
    """
    Connexion à un compte Instagram.

    - Si readonly=True : connexion anonyme (pour lire un compte source).
    - Sinon : connexion normale avec session sauvegardée.
    """

    session_file = os.path.join(shared.IG_SESSION_DIR, f"{username}.json")
    cl = Client()

    # --- Mode lecture seule (utilisé pour le compte source) ---
    if readonly:
        try:
            cl.login_anonymously()
            print(f"{shared.J}Connexion anonyme à {username} (lecture seule).{shared.S}")
            return cl
        except Exception as e:
            print(f"{shared.R}❌ Erreur de connexion anonyme pour {username}: {e}{shared.S}")
            return None

    # --- Mode normal : connexion au compte enregistré ---
    if os.path.exists(session_file):
        try:
            cl.load_settings(session_file)
            # Vérifier si la session est valide
            if not getattr(cl, "user_id", None):
                raise Exception("Session invalide, reconnexion requise.")
            print(f"{shared.V}✅ Session chargée pour {username}.{shared.S}")
            return cl
        except Exception as e:
            print(f"{shared.R}⚠️ Erreur de chargement de session : {e}{shared.S}")
            if password:
                try:
                    cl = Client()
                    cl.login(username, password)
                    cl.dump_settings(session_file)
                    print(f"{shared.V}🔑 Session recréée pour {username}.{shared.S}")
                    return cl
                except Exception as e2:
                    print(f"{shared.R}❌ Erreur lors de la reconnexion : {e2}{shared.S}")
                    return None
            else:
                print(f"{shared.R}Mot de passe requis pour rétablir la session de {username}.{shared.S}")
                return None

    # --- Première connexion (aucune session trouvée) ---
    if not password:
        print(f"{shared.R}Mot de passe requis pour la première connexion de {username}.{shared.S}")
        return None

    try:
        cl.login(username, password)
        cl.dump_settings(session_file)
        print(f"{shared.V}✅ Nouvelle session créée pour {username}.{shared.S}")
        return cl
    except Exception as e:
        print(f"{shared.R}❌ Erreur de connexion pour {username}: {e}{shared.S}")
        return None
def get_password_for_username(username):
    compte_path = os.path.join(shared.BASE_DIR, "Compte.txt")
    if not os.path.exists(compte_path):
        return None
    with open(compte_path, 'r') as f:
        for line in f:
            if '|' in line:
                user, pwd = line.strip().split('|', 1)
                if user == username:
                    return pwd
    return None

def add_account_by_cookie():
    from core.utils import clear
    clear()
    print(f"{shared.o}--- Ajouter un compte Instagram par sessionid ---{shared.S}")
    username = input(f"{shared.o}Nom d'utilisateur Instagram : {shared.vi}").strip()
    sessionid = input(f"{shared.o}SessionID Instagram (sessionid cookie) : {shared.vi}").strip()
    cl = Client()
    session_file = os.path.join(shared.IG_SESSION_DIR, f"{username}.json")
    try:
        cl.login_by_sessionid(sessionid)
        cl.dump_settings(session_file)
        marques = ['TCL','TECNO','SAMSUNG','ITEL','VIVO','REDMI','MEIZU','HUAWEI','HONOR','ONE PLUS','REALME','SONY','POCO','DOCOMO','OPPO','NOKIA']
        manufacturer = random.choice(marques)
        user_agent = shared.user_agent_generator()
        fingerprint = str(uuid.uuid4())
        with open(session_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        data['country'] = 'MG'
        data['manufacturer'] = manufacturer
        data['user_agent'] = user_agent
        data['fingerprint'] = fingerprint
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(data, f)
        accounts_path = os.path.join(shared.BASE_DIR, "insta-acct.txt")
        with open(accounts_path, 'a') as f:
            f.write(f"{username}\n")
        print(f"{shared.V}[√] Compte ajouté avec sessionid valide.{shared.S}")
        time.sleep(2)
    except Exception as e:
        print(f"{shared.R}[-] SessionID invalide ou expiré : {e}{shared.S}")
        time.sleep(3)

def add_account_by_login():
    from core.utils import clear
    clear()
    print(f"{shared.o}--- Ajouter un compte Instagram par identifiants ---{shared.S}")
    username = input(f"{shared.o}Nom d'utilisateur Instagram : {shared.vi}").strip()
    pwd = input(f"{shared.o}Mot de passe : {shared.vi}").strip()
    cl = Client()
    session_file = os.path.join(shared.IG_SESSION_DIR, f"{username}.json")
    try:
        cl.login(username, pwd)
        cl.dump_settings(session_file)
        marques = ['TCL','TECNO','SAMSUNG','ITEL','VIVO','REDMI','MEIZU','HUAWEI','HONOR','ONE PLUS','REALME','SONY','POCO','DOCOMO','OPPO','NOKIA']
        manufacturer = random.choice(marques)
        user_agent = shared.user_agent_generator()
        fingerprint = str(uuid.uuid4())
        with open(session_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        data['country'] = 'MG'
        data['manufacturer'] = manufacturer
        data['user_agent'] = user_agent
        data['fingerprint'] = fingerprint
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(data, f)
        accounts_path = os.path.join(shared.BASE_DIR, "insta-acct.txt")
        with open(accounts_path, 'a') as f:
            f.write(f"{username}\n")
        print(f"{shared.V}[√] Compte ajouté et session sauvegardée.{shared.S}")
        time.sleep(2)
    except Exception as e:
        print(f"{shared.R}[-] Connexion échouée : {e}{shared.S}")
        time.sleep(3)

def delete_instagram_account():
    from core.utils import clear
    clear()
    print(f"{shared.o}--- Supprimer un compte Instagram ---{shared.S}")
    accounts_path = os.path.join(shared.BASE_DIR, "insta-acct.txt")
    if not os.path.exists(accounts_path):
        print(f"{shared.R}Aucun compte à supprimer.{shared.S}")
        time.sleep(2)
        return
    with open(accounts_path, 'r') as f:
        accounts = [line.strip() for line in f if line.strip()]
    if not accounts:
        print(f"{shared.R}Aucun compte à supprimer.{shared.S}")
        time.sleep(2)
        return
    print(f"{shared.B}Comptes Instagram enregistrés :{shared.S}")
    for idx, acc in enumerate(accounts, 1):
        print(f"{shared.J}[{idx}] {acc}{shared.S}")
    try:
        choice = int(input(f"{shared.o}Numéro du compte à supprimer : {shared.vi}"))
        if 1 <= choice <= len(accounts):
            user_to_delete = accounts[choice - 1]
            with open(accounts_path, 'w') as f:
                for acc in accounts:
                    if acc != user_to_delete:
                        f.write(acc + '\n')
            session_file = os.path.join(shared.IG_SESSION_DIR, f"{user_to_delete}.json")
            if os.path.exists(session_file):
                os.remove(session_file)
            print(f"{shared.V}Compte {user_to_delete} supprimé avec succès.{shared.S}")
        else:
            print(f"{shared.R}Choix invalide.{shared.S}")
    except Exception as e:
        print(f"{shared.R}Erreur : {e}{shared.S}")
    time.sleep(2)
