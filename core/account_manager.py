# core/account_manager.py
import os, time, sys
from core import shared, state_manager, instagram_client, task_manager
from core.telegram_client import telegram, message, insta
from core.utils import clear

var = []
def menu():
    global var
    clear()
    print(f"\033[1;96m[Licence]\033[0m {__import__('core.auth').auth.get_days_left_str() if hasattr(__import__('core.auth').auth, 'get_days_left_str') else ''}")
    print(f"{shared.o}[{shared.V}1{shared.o}] Démarrer les tâche automatiques")
    print(f"{shared.o}[{shared.V}2{shared.o}] Gérer les comptes")
    print(f"{shared.o}[{shared.V}3{shared.o}] Voir les statistiques")
    print(f"{shared.o}[{shared.V}4{shared.o}] Déconnexion Telegram")
    print(f"{shared.o}[{shared.V}5{shared.o}] Ajouter un compte Instagram par sessionid")
    print(f"{shared.o}[{shared.V}6{shared.o}] Ajouter un compte Instagram par identifiants")
    print(f"{shared.o}[{shared.V}7{shared.o}] Supprimer un compte Instagram")
    print(f"{shared.o}[{shared.V}8{shared.o}] Mettre à jour le bot")
    print(f"{shared.o}[{shared.V}9{shared.o}] Restaurer un compte en attente (on hold)")
    print(f"{shared.o}[{shared.V}0{shared.o}] Quitter")
    print(f"{shared.o}═════════════════════════════════════════")
    sel = input(f"{shared.o}[{shared.V}?{shared.o}] Votre choix : {shared.B}")
    if sel == "1":
        var.clear()
        var.append("1")
        number()
    elif sel == "2":
        var.clear()
        var.append("2")
        menu()
    elif sel == "3":
        show_statistics()
    elif sel == "4":
        try:
            os.system("rm -r sessions")
            os.system("rm number.txt")
        except Exception:
            pass
        clear()
        print(f"{shared.r}Déconnexion réussie{shared.S}")
        time.sleep(4)
        menu()
    elif sel == "5":
        instagram_client.add_account_by_cookie()
        menu()
    elif sel == "6":
        instagram_client.add_account_by_login()
        menu()
    elif sel == "7":
        instagram_client.delete_instagram_account()
        menu()
    elif sel == "8":
        update_bot()
    elif sel == "9":
        restore_on_hold_account()
    elif sel == "0":
        sys.exit(0)
    else:
        menu()

def number():
    clear()
    try:
        phone=open("number.txt","r").read()
    except:
        phone=input(f"{shared.o}[{shared.V}?{shared.o}] Numéro de téléphone T/G : {shared.vi}")
        open("number.txt","w").write(phone)
    telegram(phone, return_data=False)

def managers():
    from core.telegram_client import managers as _managers
    return _managers()

def account():
    client = shared.clien[0]
    state_manager.load_on_hold_accounts()
    while True:
        try:
            path = os.path.join(shared.BASE_DIR, "insta-acct.txt")
            if os.path.exists(path):
                all_accounts = [line.strip() for line in open(path, 'r').readlines() if line.strip()]
                active_accounts_exist = any(user not in shared.accounts_with_no_tasks for user in all_accounts)
                if not active_accounts_exist:
                    print(f"{shared.J}Tous les comptes sont en attente ou le fichier est vide.{shared.S}")
                    print(f"{shared.J}Utilisez l'option 6 du menu pour réactiver des comptes.{shared.S}")
                    time.sleep(4)
                    menu()
                    return
                for user in all_accounts:
                    if user in shared.accounts_with_no_tasks:
                        continue
                    try:
                        action_state = state_manager.load_action_state()
                        daily_state = state_manager.load_daily_state()
                        today = time.strftime('%Y-%m-%d')
                        if user in daily_state and daily_state[user].get('date') == today:
                            blocked = all(daily_state[user][a] >= shared.DAILY_LIMITS[a] for a in shared.ACTION_TYPES)
                            if blocked:
                                print(f"{shared.J}[!] {user} a atteint ses limites journalières, passage au suivant.{shared.S}")
                                if user not in shared.accounts_with_no_tasks:
                                    shared.accounts_with_no_tasks.append(user)
                                continue
                        channel_entity = client.get_entity("@SmmKingdomTasksBot")
                        client.send_message(entity=channel_entity, message=f"Instagram")
                        loop = 0
                        while True:
                            loop += 1
                            try:
                                if insta() in "Instagram":
                                    if loop <= 10:
                                        sys.stdout.write(f"\rInstagram {loop}s\r")
                                        sys.stdout.flush()
                                        time.sleep(0.1)
                                    else:
                                        client.send_message(entity=channel_entity, message="Instagram")
                                        break
                                else:
                                    break
                            except Exception as e:
                                print(f"{shared.R}Erreur lors de l'attente de réponse du bot: {e}{shared.S}")
                                break
                        client.send_message(entity=channel_entity, message=f"{user}")
                        styled_user = f"\033[1;96m\033[4m{user}\033[0m"
                        print(f"{shared.o}[{shared.B}•{shared.o}] Nom d'utilisateur : {styled_user}{shared.S}")
                        try:
                            mss = message()
                            if "Sorry" in mss:
                                continue
                            elif "▪️ Action :" in mss:
                                task_manager.task(user)
                                print(f"\033[1;96m[SUCCÈS] Tâche effectuée pour {styled_user}\033[0m")
                                continue
                            elif "🟡 Account" in mss:
                                print(f"{shared.co}{mss}{shared.S}")
                                if user not in shared.accounts_with_no_tasks:
                                    shared.accounts_with_no_tasks.append(user)
                                    state_manager.save_on_hold_accounts()
                                time.sleep(2)
                                continue
                            else:
                                time.sleep(4)
                                task_manager.task(user)
                                print(f"\033[1;96m[SUCCÈS] Tâche effectuée pour {styled_user}\033[0m")
                                continue
                        except Exception as e:
                            print(f"{shared.R}Erreur lors du traitement du message pour {user}: {e}{shared.S}")
                            continue
                    except Exception as e:
                        print(f"{shared.R}Erreur générale pour {user}: {e}{shared.S}")
                        print(f"{shared.J}Continuation avec le prochain utilisateur...{shared.S}")
                        continue
            else:
                os.system("clear")
                u = (f"{shared.r}Aucun fichier trouvé : SmmKingdomTask/insta-acct.txt\n{shared.S}")
                for ix in u:
                    print(ix, end='', flush=True)
                    time.sleep(0.1)
                menu()
                return
        except Exception as e:
            print(f"{shared.R}Erreur critique dans la boucle principale: {e}{shared.S}")
            print(f"{shared.J}Redémarrage de la boucle dans 10 secondes...{shared.S}")
            time.sleep(10)
            continue

def show_statistics():
    clear()
    print(f"{shared.o}═════════════════════════════════════════")
    print(f"{shared.vi}📊 STATISTIQUES DU BOT{shared.S}")
    print(f"{shared.o}═════════════════════════════════════════")
    try:
        accounts_path = os.path.join(shared.BASE_DIR, "insta-acct.txt")
        if os.path.exists(accounts_path):
            with open(accounts_path, 'r') as f:
                all_accounts = [line.strip() for line in f if line.strip()]
            print(f"{shared.B}[{shared.V}•{shared.B}] {shared.o}Comptes Instagram enregistrés : {shared.vi}{len(all_accounts)}{shared.S}")
            active_accounts = [user for user in all_accounts if user not in shared.accounts_with_no_tasks]
            on_hold_count = len(shared.accounts_with_no_tasks)
            print(f"{shared.B}[{shared.V}•{shared.B}] {shared.o}Comptes actifs : {shared.V}{len(active_accounts)}{shared.S}")
            print(f"{shared.B}[{shared.V}•{shared.B}] {shared.o}Comptes en attente : {shared.J}{on_hold_count}{shared.S}")
            action_state = state_manager.load_action_state()
            daily_state = state_manager.load_daily_state()
            today = time.strftime('%Y-%m-%d')
            print(f"\n{shared.o}📈 ACTIONS AUJOURD'HUI ({today}){shared.S}")
            print(f"{shared.o}═════════════════════════════════════════")
            total_actions = {'follow': 0, 'like': 0, 'comment': 0, 'story': 0}
            for user in all_accounts:
                if user in daily_state and daily_state[user].get('date') == today:
                    for action_type in shared.ACTION_TYPES:
                        total_actions[action_type] += daily_state[user].get(action_type, 0)
            for action_type in shared.ACTION_TYPES:
                current = total_actions[action_type]
                limit = shared.DAILY_LIMITS[action_type]
                percentage = (current / limit * 100) if limit > 0 else 0
                bar = "█" * int(percentage / 10) + "░" * (10 - int(percentage / 10))
                print(f"{shared.B}[{shared.V}•{shared.B}] {shared.o}{action_type.upper()} : {shared.vi}{current}{shared.o}/{shared.vi}{limit}{shared.o} ({percentage:.1f}%){shared.S}")
                print(f"    {bar} {percentage:.1f}%")
            print(f"\n{shared.o}⏰ LIMITES HORAIRES{shared.S}")
            print(f"{shared.o}═════════════════════════════════════════")
            for action_type in shared.ACTION_TYPES:
                current_hourly = 0
                for user in action_state:
                    if user in action_state and action_type in action_state[user]:
                        current_hourly += action_state[user][action_type].get('count', 0)
                limit_hourly = shared.ACTION_LIMITS[action_type]
                print(f"{shared.B}[{shared.V}•{shared.B}] {shared.o}{action_type.upper()} : {shared.vi}{current_hourly}{shared.o}/{shared.vi}{limit_hourly}{shared.o} par heure{shared.S}")
        else:
            print(f"{shared.R}Aucun compte Instagram enregistré.{shared.S}")
    except Exception as e:
        print(f"{shared.R}Erreur lors du chargement des statistiques : {e}{shared.S}")
    print(f"\n{shared.o}═════════════════════════════════════════")
    input(f"{shared.o}Appuyez sur Entrée pour retourner au menu...{shared.S}")
    menu()

def update_bot():
    clear()
    print(f"{shared.o}--- Mise à jour du Bot ---{shared.S}")
    try:
        print(f"{shared.Bl}Téléchargement de la dernière version...{shared.S}")
        url = "https://raw.githubusercontent.com/Razafimitahiry/serverSmm/refs/heads/main/tahBeKetrika.py"
        import requests
        response = requests.get(url)
        response.raise_for_status()
        with open(__file__, 'w', encoding='utf-8') as f:
            f.write(response.text)
        print(f"{shared.V}Mise à jour réussie ! Le script va redémarrer.{shared.S}")
        time.sleep(3)
        os.execv(sys.executable, ['python'] + sys.argv)
    except requests.exceptions.RequestException as e:
        print(f"{shared.R}Erreur lors du téléchargement de la mise à jour: {e}{shared.S}")
        print(f"{shared.J}Veuillez réessayer plus tard ou mettre à jour manuellement depuis GitHub.{shared.S}")
        time.sleep(5)
        menu()
    except Exception as e:
        print(f"{shared.R}Une erreur est survenue lors de la mise à jour: {e}{shared.S}")
        time.sleep(5)
        menu()

def restore_on_hold_account():
    from core.utils import clear
    clear()
    print(f"{shared.o}--- Gérer les comptes en attente (on hold) ---{shared.S}")
    state_manager.load_on_hold_accounts()
    if not shared.accounts_with_no_tasks:
        print(f"{shared.V}Aucun compte en attente à gérer.{shared.S}")
        time.sleep(2)
        menu()
        return
    print(f"{shared.B}Comptes en attente :{shared.S}")
    for idx, acc in enumerate(shared.accounts_with_no_tasks, 1):
        print(f"{shared.J}[{idx}] {acc}{shared.S}")
    print(f"\n{shared.R}Tapez SUPPRIMER pour tout supprimer ou le numéro d'un compte à supprimer un à un.{shared.S}")
    print(f"{shared.V}Tapez RESTAURATION pour restaurer automatiquement tous les comptes restaurables sans mot de passe.{shared.S}")
    try:
        choice = input(f"{shared.o}Votre choix : {shared.vi}").strip()
        if choice.upper() == 'SUPPRIMER':
            shared.accounts_with_no_tasks.clear()
            state_manager.save_on_hold_accounts()
            print(f"{shared.V}Tous les comptes en attente ont été supprimés avec succès.{shared.S}")
            time.sleep(2)
            menu()
            return
        elif choice.upper() == 'RESTAURATION':
            restored = []
            not_restored = []
            for username in shared.accounts_with_no_tasks[:]:
                session_file = os.path.join(shared.IG_SESSION_DIR, f"{username}.json")
                if os.path.exists(session_file):
                    try:
                        cl = instagram_client.ig_connect(username)
                        cl.account_info()
                        restored.append(username)
                        shared.accounts_with_no_tasks.remove(username)
                    except Exception:
                        not_restored.append(username)
                else:
                    not_restored.append(username)
            state_manager.save_on_hold_accounts()
            print(f"{shared.V}{len(restored)} compte(s) restauré(s) automatiquement sans mot de passe.{shared.S}")
            if not_restored:
                print(f"{shared.J}Comptes restant à restaurer manuellement : {', '.join(not_restored)}{shared.S}")
            time.sleep(3)
            menu()
            return
        elif choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(shared.accounts_with_no_tasks):
                username = shared.accounts_with_no_tasks[idx - 1]
                shared.accounts_with_no_tasks.remove(username)
                state_manager.save_on_hold_accounts()
                print(f"{shared.V}Compte {username} supprimé de la liste d'attente.{shared.S}")
                time.sleep(2)
                menu()
                return
            else:
                print(f"{shared.R}Choix invalide.{shared.S}")
                time.sleep(2)
                menu()
                return
        else:
            print(f"{shared.R}Entrée invalide.{shared.S}")
            time.sleep(2)
            menu()
            return
    except Exception as e:
        print(f"{shared.R}Erreur : {e}{shared.S}")
        time.sleep(2)
    menu()
