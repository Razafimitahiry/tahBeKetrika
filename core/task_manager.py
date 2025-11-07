# core/task_manager.py
import os
import re, time, random, sys
from core import shared, instagram_client, state_manager
from core.telegram_client import message, insta, coms, coms1
from core import shared as sh

def task(user):
    global shared
    try:
        if shared.lock_post_story:
            print(f"{shared.J}⏸ Pause : une synchronisation post/story est en cours...{shared.S}")
            time.sleep(2)
            return task(user)  # relance la tâche après la copie

        if not _initialize_task_state(user):
            return None

        time.sleep(2)
        # client entity used inside others via shared.clien
        mss = message()

        if "▪️ Action :" in mss:
            return _handle_action_task(user, mss)
        elif "Sorry" in mss:
            return _handle_sorry_message(user)
        elif "🟡 Account" in mss:
            return _handle_yellow_account_message(user, mss)
        else:
            return _handle_other_messages(user, mss)
    except Exception as e:
        print(f"{shared.R}Erreur dans la tâche pour {user}: {e}{shared.S}")
        print(f"{shared.J}Continuation avec le prochain utilisateur...{shared.S}")
        return None

def _initialize_task_state(user):
    from core.task_manager import reactivate_accounts
    reactivate_accounts()
    action_state = state_manager.load_action_state()
    daily_state = state_manager.load_daily_state()
    on_hold_action = state_manager.load_on_hold_action()
    today = time.strftime('%Y-%m-%d')

    if user not in action_state:
        action_state[user] = {a: {'count': 0, 'last_reset': time.time()} for a in shared.ACTION_TYPES}

    if user not in daily_state or daily_state[user].get('date') != today:
        daily_state[user] = {'date': today, 'follow': 0, 'like': 0, 'comment': 0, 'story': 0}

    state_manager.save_action_state(action_state)
    state_manager.save_daily_state(daily_state)
    state_manager.save_on_hold_action(on_hold_action)

    accounts_path = os.path.join(shared.BASE_DIR, "insta-acct.txt")
    if os.path.exists(accounts_path):
        with open(accounts_path, 'r') as f:
            all_accounts = [line.strip() for line in f if line.strip()]
        if all_accounts_blocked(daily_state, all_accounts):
            print(f"{shared.R}Tous les comptes ont atteint leur limite journalière. Arrêt du programme jusqu'à demain.{shared.S}")
            sys.exit(0)
    return True

def _determine_action_type(mss):
    if "the post" in mss:
        return 'like'
    elif "Follow" in mss:
        return 'follow'
    elif "the comment" in mss:
        return 'comment'
    elif "the story" in mss:
        return 'story'
    return None

def _check_action_limits(user, action_type):
    action_state = state_manager.load_action_state()
    daily_state = state_manager.load_daily_state()
    on_hold_action = state_manager.load_on_hold_action()

    for entry in on_hold_action.get(action_type, []):
        if entry['user'] == user:
            if time.time() - entry['hold_time'] < 3600:
                if user not in shared.accounts_with_no_tasks:
                    shared.accounts_with_no_tasks.append(user)
                return False
            else:
                on_hold_action[action_type] = [e for e in on_hold_action[action_type] if e['user'] != user]
                state_manager.save_on_hold_action(on_hold_action)
                if user in shared.accounts_with_no_tasks:
                    shared.accounts_with_no_tasks.remove(user)
                    state_manager.save_on_hold_accounts()

    if daily_state[user][action_type] >= shared.DAILY_LIMITS[action_type]:
        print(f"{shared.R}Limite journalière atteinte pour {user} ({action_type}). Mise en attente jusqu'à demain.{shared.S}")
        if user not in shared.accounts_with_no_tasks:
            shared.accounts_with_no_tasks.append(user)
            state_manager.save_on_hold_accounts()
        return False

    if action_state[user][action_type]['count'] >= shared.ACTION_LIMITS[action_type]:
        print(f"{shared.J}Limite horaire atteinte pour {user} ({action_type}). Mise en attente 1h.{shared.S}")
        on_hold_action[action_type].append({'user': user, 'hold_time': time.time()})
        state_manager.save_on_hold_action(on_hold_action)
        if user not in shared.accounts_with_no_tasks:
            shared.accounts_with_no_tasks.append(user)
            state_manager.save_on_hold_accounts()
        return False

    return True

def _execute_action(user, action_type, mss):
    link = re.search('▪️ Link :\n(.*?)\n▪️ Action :', str(mss)).group(1)
    if action_type == 'like':
        return _execute_like_action(user, link)
    elif action_type == 'follow':
        return _execute_follow_action(user, link)
    elif action_type == 'comment':
        return _execute_comment_action(user, link)
    elif action_type == 'story':
        return _execute_story_action(user, link)
    return None

def _handle_action_task(user, mss):
    action_type = _determine_action_type(mss)
    if not action_type:
        return None
    if not _check_action_limits(user, action_type):
        return None
    return _execute_action(user, action_type, mss)

def _execute_like_action(user, link):
    print(f"{shared.vi}Lien du post : {shared.B}{link}{shared.S}")
    shared.human_delay()
    try:
        cl = instagram_client.ig_connect(user, instagram_client.get_password_for_username(user))
        media_id = cl.media_pk_from_url(link)
        cl.media_like(media_id)
        print(f"{shared.vi}[{shared.V}√{shared.vi}] {shared.V}Like réussi{shared.S}")
        try:
            cl.feed_timeline()
            time.sleep(2)
        except Exception as e:
            print(f"{shared.J}Scroll down simulé échoué : {e}{shared.S}")
        _update_action_counters(user, 'like')
        shared.clien[0].send_message(entity=shared.clien[0].get_entity("@SmmKingdomTasksBot"), message="✅Completed")
        shared.human_delay()
        task(user)
        return None
    except Exception as e:
        print(f"{shared.vi}[{shared.R}x{shared.vi}] {shared.R}Échec du Like: {e}{shared.S}")
        if "KeyError: 'data'" in str(e) or "no longer available" in str(e):
            print(f"{shared.R}Le post n'est plus disponible ou le lien est invalide.{shared.S}")
        elif "already liked" in str(e):
            print(f"{shared.J}Post déjà liké{shared.S}")
        shared.clien[0].send_message(entity=shared.clien[0].get_entity("@SmmKingdomTasksBot"), message="✅Completed")
        shared.human_delay()
        task(user)
        return None

def _execute_follow_action(user, link):
    print(f"{shared.vi}Lien utilisateur : {shared.B}{link}{shared.S}")
    shared.human_delay()
    try:
        cl = instagram_client.ig_connect(user, instagram_client.get_password_for_username(user))
        username = link.rstrip('/').split('/')[-1]
        if not username or username == "":
            shared.clien[0].send_message(entity=shared.clien[0].get_entity("@SmmKingdomTasksBot"), message="✅Completed")
            shared.human_delay()
            task(user)
            return None
        user_id = cl.user_id_from_username(username)
        cl.user_follow(user_id)
        print(f"{shared.vi}[{shared.V}√{shared.vi}] {shared.V}Follow réussi{shared.S}")
        try:
            cl.feed_timeline()
            time.sleep(2)
        except Exception as e:
            print(f"{shared.J}{e}{shared.S}")
        _update_action_counters(user, 'follow')
        shared.clien[0].send_message(entity=shared.clien[0].get_entity("@SmmKingdomTasksBot"), message="✅Completed")
        shared.human_delay()
        task(user)
        return None
    except Exception as e:
        print(f"{shared.vi}[{shared.R}x{shared.vi}] {shared.R}Échec du Follow: {e}{shared.S}")
        if "User not found" in str(e) or "404" in str(e):
            print(f"{shared.J}Utilisateur non trouvé ou compte privé/supprimé{shared.S}")
        elif "already following" in str(e):
            print(f"{shared.J}Déjà en train de suivre cet utilisateur{shared.S}")
        shared.clien[0].send_message(entity=shared.clien[0].get_entity("@SmmKingdomTasksBot"), message="✅Completed")
        shared.human_delay()
        task(user)
        return None

def _execute_comment_action(user, link):
    print(f"{shared.vi}Lien du commentaire : {shared.B}{link}{shared.S}")
    delay = random.randint(350, 400)
    time.sleep(delay)
    mss_comment = coms(user)
    print(f"{shared.J}{mss_comment}{shared.S}")
    try:
        cl = instagram_client.ig_connect(user, instagram_client.get_password_for_username(user))
        media_id = cl.media_pk_from_url(link)
        cl.media_comment(media_id, mss_comment)
        print(f"{shared.vi}[{shared.V}+{shared.vi}] {shared.V}Commentaire réussi{shared.S}")
        try:
            cl.feed_timeline()
            time.sleep(2)
        except Exception as e:
            print(f"{shared.J}Scroll down simulé échoué : {e}{shared.S}")
        _update_action_counters(user, 'comment')
        shared.clien[0].send_message(entity=shared.clien[0].get_entity("@SmmKingdomTasksBot"), message="✅Completed")
        shared.human_delay()
        task(user)
        return None
    except Exception as e:
        print(f"{shared.vi}[{shared.R}x{shared.vi}] {shared.R}Échec du commentaire: {e}{shared.S}")
        if "KeyError: 'data'" in str(e) or "no longer available" in str(e):
            print(f"{shared.R}Le post n'est plus disponible ou le lien est invalide.{shared.S}")
        elif "commenting is disabled" in str(e):
            print(f"{shared.J}Les commentaires sont désactivés sur ce post{shared.S}")
        elif "spam" in str(e).lower():
            print(f"{shared.J}Commentaire détecté comme spam{shared.S}")
        shared.clien[0].send_message(entity=shared.clien[0].get_entity("@SmmKingdomTasksBot"), message="✅Completed")
        shared.human_delay()
        task(user)
        return None

def _execute_story_action(user, link):
    print(f"{shared.vi}Lien du story : {shared.B}{link}{shared.S}")
    shared.human_delay()
    try:
        cl = instagram_client.ig_connect(user, instagram_client.get_password_for_username(user))
        media_id = cl.media_pk_from_url(link)
        cl.media_like(media_id)
        print(f"{shared.vi}[{shared.V}√{shared.vi}] {shared.V}Story like réussi{shared.S}")
        _update_action_counters(user, 'story')
        shared.clien[0].send_message(entity=shared.clien[0].get_entity("@SmmKingdomTasksBot"), message="✅Completed")
        shared.human_delay()
        task(user)
        return None
    except Exception as e:
        print(f"{shared.vi}[{shared.R}x{shared.vi}] {shared.R}Échec du Story like: {e}{shared.S}")
        if "KeyError: 'data'" in str(e) or "no longer available" in str(e):
            print(f"{shared.R}Le story n'est plus disponible ou le lien est invalide.{shared.S}")
        elif "already liked" in str(e):
            print(f"{shared.J}Story déjà liké{shared.S}")
        shared.clien[0].send_message(entity=shared.clien[0].get_entity("@SmmKingdomTasksBot"), message="✅Completed")
        shared.human_delay()
        task(user)
        return None

def _update_action_counters(user, action_type):
    action_state = state_manager.load_action_state()
    daily_state = state_manager.load_daily_state()
    action_state[user][action_type]['count'] += 1
    daily_state[user][action_type] += 1
    state_manager.save_action_state(action_state)
    state_manager.save_daily_state(daily_state)

def _handle_sorry_message(user):
    print(f"{shared.J} {user}{shared.S}")
    return None

def _handle_yellow_account_message(user, mss):
    print(f"{shared.co}{mss}{shared.S}")
    if user not in shared.accounts_with_no_tasks:
        shared.accounts_with_no_tasks.append(user)
        state_manager.save_on_hold_accounts()
        print(f"{shared.J}[-] {user} ajouté à la liste d'attente.{shared.S}")
    time.sleep(2)
    return None

def _handle_other_messages(user, mss):
    if "Completed" in mss:
        return _handle_completed_message(user)
    elif user in mss:
        return _handle_user_message(user)
    else:
        return _handle_comment_message(user, mss)

def _handle_completed_message(user):
    i = 0
    while True:
        i += 1
        if message() in "✅Completed":
            if i <= 15:
                sys.stdout.write(f"\r✅Completed {i}s\r")
                sys.stdout.flush()
                time.sleep(0.1)
            else:
                shared.clien[0].send_message(entity=shared.clien[0].get_entity("@SmmKingdomTasksBot"), message="✅Completed")
                task(user)
                return None
        else:
            break
    task(user)
    return None

def _handle_user_message(user):
    a = 0
    while True:
        a += 1
        if message() in user:
            if a <= 15:
                sys.stdout.write(f"\r{user} {a}s\r")
                sys.stdout.flush()
                time.sleep(0.1)
            else:
                shared.clien[0].send_message(entity=shared.clien[0].get_entity("@SmmKingdomTasksBot"), message=f"{user}")
                return None
        else:
            break
    return None

def _handle_comment_message(user, mss):
    try:
        cmt = coms1()
        link = re.search('▪️ Link :\n(.*?)\n▪️ Action :', str(cmt)).group(1)
        print(f"{shared.vi}Lien du commentaire : {shared.B}{link}{shared.S}")
        print(f"{shared.J}{mss}")
        cl = instagram_client.ig_connect(user, instagram_client.get_password_for_username(user))
        media_id = cl.media_pk_from_url(link)
        cl.media_comment(media_id, mss)
        print(f"{shared.vi}[{shared.V}√{shared.vi}] {shared.V}Commentaire réussi{shared.S}")
        shared.clien[0].send_message(entity=shared.clien[0].get_entity("@SmmKingdomTasksBot"), message="✅Completed")
        task(user)
        return None
    except Exception as e:
        print(f"{shared.vi}[{shared.R}x{shared.vi}] {shared.R}Échec du commentaire: {e}{shared.S}")
        if "KeyError: 'data'" in str(e) or "no longer available" in str(e):
            print(f"{shared.R}Le post n'est plus disponible ou le lien est invalide.{shared.S}")
        shared.clien[0].send_message(entity=shared.clien[0].get_entity("@SmmKingdomTasksBot"), message="✅Completed")
        task(user)
        return None

def reactivate_accounts():
    on_hold_action = state_manager.load_on_hold_action()
    now = time.time()
    changed = False
    for action in shared.ACTION_TYPES:
        new_list = []
        for entry in on_hold_action.get(action, []):
            user, hold_time = entry['user'], entry['hold_time']
            if now - hold_time >= 3600:
                print(f"{shared.V}Réactivation automatique de {user} pour l'action {action}.{shared.S}")
                changed = True
            else:
                new_list.append(entry)
        on_hold_action[action] = new_list
    if changed:
        state_manager.save_on_hold_action(on_hold_action)

def all_accounts_blocked(daily_state, accounts):
    today = time.strftime('%Y-%m-%d')
    for user in accounts:
        if user not in daily_state or daily_state[user].get('date') != today:
            return False
        for action in shared.ACTION_TYPES:
            if daily_state[user][action] < shared.DAILY_LIMITS[action]:
                return False
    return True
