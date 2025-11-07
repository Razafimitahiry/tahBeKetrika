import os
import re
import time
import hashlib
from core import shared, telegram_client, instagram_client, utils


def hash_media(media):
    """Crée une empreinte unique (hash) pour identifier un post."""
    data = f"{media.media_type}_{media.caption_text or ''}_{media.thumbnail_url or ''}"
    return hashlib.md5(data.encode()).hexdigest()


def handle_post_story_request(message_text):
    """
    Compare les 20 derniers posts du compte source et du compte cible,
    puis publie le premier post manquant (photo/vidéo) + une story.
    """

    # 🔒 Activer le verrou pour bloquer les autres tâches
    shared.lock_post_story = True
    start_time = time.time()

    try:
        # 🔍 Extraction des informations
        account_match = re.search(r"Account ([\w\.]+)", message_text)
        source_match = re.search(r"https://www\.instagram\.com/([\w\.]+)/", message_text)
        fix_match = re.search(r"/fix_[\w]+", message_text)

        if not account_match or not source_match:
            print(f"{shared.R}[!] Impossible d'extraire les informations du message.{shared.S}")
            return

        target_username = account_match.group(1)
        source_username = source_match.group(1)
        fix_cmd = fix_match.group(0) if fix_match else None

        print(f"{shared.o}⚙️ Synchronisation sélective pour : {shared.V}{target_username}{shared.S}")
        print(f"{shared.B}Source : https://www.instagram.com/{source_username}/{shared.S}")

        # 🔑 Connexion aux comptes Instagram
        ig_target = instagram_client.ig_connect(target_username)
        if not ig_target:
            print(f"{shared.R}❌ Impossible de se connecter à {target_username}{shared.S}")
            return

        ig_source = instagram_client.ig_connect(source_username, readonly=True)
        if not ig_source:
            print(f"{shared.R}❌ Impossible de se connecter au compte source {source_username}{shared.S}")
            return

        # 📦 Charger les 20 derniers posts
        user_source_id = ig_source.user_id_from_username(source_username)
        user_target_id = ig_target.user_id_from_username(target_username)

        source_medias = ig_source.user_medias(user_source_id, amount=20)
        target_medias = ig_target.user_medias(user_target_id, amount=20)

        target_hashes = {hash_media(m) for m in target_medias}

        # 🔎 Trouver le premier post manquant
        missing_post = None
        for media in reversed(source_medias):  # du plus ancien au plus récent
            if hash_media(media) not in target_hashes:
                missing_post = media
                break

        if not missing_post:
            print(f"{shared.J}✔️ Tous les posts du compte source sont déjà présents sur {target_username}.{shared.S}")
            return

        # 📥 Télécharger le média manquant
        caption = missing_post.caption_text or ""
        print(f"{shared.o}📸 Téléchargement du post manquant...{shared.S}")
        if missing_post.media_type == 1:
            file_path = ig_source.photo_download(missing_post.pk)
        elif missing_post.media_type == 2:
            file_path = ig_source.video_download(missing_post.pk)
        else:
            print(f"{shared.R}⚠️ Type de média non pris en charge.{shared.S}")
            return

        # 📤 Publier sur le compte cible
        print(f"{shared.V}🚀 Publication sur {target_username}...{shared.S}")
        if missing_post.media_type == 1:
            ig_target.photo_upload(file_path, caption)
        elif missing_post.media_type == 2:
            ig_target.video_upload(file_path, caption)
        print(f"{shared.V}✅ Nouveau post publié avec succès !{shared.S}")

        # 🧹 Supprimer le fichier téléchargé
        if os.path.exists(file_path):
            os.remove(file_path)

        # 🎞 Copier la dernière story du compte source
        print(f"{shared.o}📖 Copie d'une story récente...{shared.S}")
        try:
            stories = ig_source.user_stories(user_source_id)
            if stories:
                story = stories[0]
                story_path = ig_source.photo_download(story.pk)
                ig_target.photo_upload_to_story(story_path)
                print(f"{shared.V}✅ Story publiée avec succès !{shared.S}")
                os.remove(story_path)
            else:
                print(f"{shared.J}⚠️ Aucune story trouvée sur {source_username}.{shared.S}")
        except Exception as e:
            print(f"{shared.R}⚠️ Erreur pendant la copie de la story : {e}{shared.S}")

        # 📨 Envoyer la commande Telegram /fix_
        if fix_cmd:
            telegram_client.send_message_to_bot(fix_cmd)
            print(f"{shared.B}📤 Commande {fix_cmd} envoyée au bot Telegram.{shared.S}")

        elapsed = round(time.time() - start_time, 1)
        print(f"{shared.V}🎯 Synchronisation terminée en {elapsed}s, reprise des tâches normales...{shared.S}")
        time.sleep(2)

    except Exception as e:
        print(f"{shared.R}❌ Erreur pendant la publication : {e}{shared.S}")

    finally:
        # 🔓 Désactiver le verrou dans tous les cas
        shared.lock_post_story = False


# ⚙️ Utilitaire (inutile si déjà défini dans telegram_client.py)
def send_message_to_bot(message):
    """Envoie un message texte au bot Telegram SmmKingdomTask."""
    try:
        shared.client.send_message("SmmKingdomTasksBot", message)
    except Exception as e:
        print(f"{shared.R}Erreur lors de l’envoi du message Telegram : {e}{shared.S}")
