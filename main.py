# main.py
import sys, time
from core.utils import clear
from core import auth, state_manager, shared
from core.account_manager import menu
from core.utils import clear as utils_clear

if __name__ == "__main__":
    try:
        utils_clear()
        print(shared.logo)
        if not auth.authenticate_user():
            sys.exit(1)
        auth.auto_check_license(interval_minutes=5)
        state_manager.load_on_hold_accounts()
        print(f"\n{shared.V}🚀 Démarrage du bot...{shared.S}")
        time.sleep(2)
        menu()
    except KeyboardInterrupt:
        print(f"\n{shared.R}🛑 Interruption par l'utilisateur{shared.S}")
        sys.exit(0)
    except Exception as e:
        print(f"\n{shared.R}💥 Erreur critique: {e}{shared.S}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        if shared.clien and len(shared.clien)>0:
            try:
                if hasattr(shared.clien[0], "is_connected") and shared.clien[0].is_connected():
                    print(f"{shared.Bl}Déconnexion du client Telegram...{shared.S}")
                    try:
                        shared.clien[0].disconnect()
                    except Exception as e:
                        print(f"{shared.J}Avertissement lors de la déconnexion : {e}{shared.S}")
            except Exception:
                pass
        print(f"{shared.V}Script terminé.{shared.S}")
