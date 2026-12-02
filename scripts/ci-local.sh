#!/bin/bash
# Sans argument : CI complète (--all) ; dépôt public : pas de CI GitHub, c'est la seule CI (aussi au pre-push).
exec "${SOCLE_ROOT:-$HOME/Project/projetMere}/plugin/bin/socle" ci "${@:---all}"
