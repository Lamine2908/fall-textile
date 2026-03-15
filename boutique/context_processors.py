from .models import Parametres, THEMES, Message


def parametres_globaux(request):
    try:
        params = Parametres.get()
        theme = THEMES.get(params.theme_couleur, THEMES['gold'])
        nb_messages = 0
        if request.user.is_authenticated:
            from .models import MessageLu
            messages_recus = Message.objects.filter(destinataires=request.user)
            lus_ids = MessageLu.objects.filter(
                utilisateur=request.user).values_list('message_id', flat=True)
            nb_messages = messages_recus.exclude(id__in=lus_ids).count()
        return {
            'params': params,
            'theme': theme,
            'nb_messages_non_lus': nb_messages,
        }
    except Exception:
        return {
            'params': None,
            'theme': THEMES['gold'],
            'nb_messages_non_lus': 0,
        }
