from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def role_required(*roles):
    """Décorateur pour restreindre l'accès par rôle."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            try:
                role = request.user.profil.role
            except Exception:
                role = None
            if role in roles or request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            messages.error(request, "Accès refusé. Vous n'avez pas les droits nécessaires.")
            return redirect('boutique:dashboard')
        return wrapper
    return decorator


def admin_only(view_func):
    return role_required('admin')(view_func)


def dg_or_admin(view_func):
    return role_required('admin', 'dg')(view_func)


def vendeur_or_above(view_func):
    return role_required('admin', 'dg', 'vendeur')(view_func)
