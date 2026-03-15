from django.urls import path
from . import views

app_name = 'boutique'

urlpatterns = [
    # Dashboard
    path('',                                    views.dashboard,              name='dashboard'),

    # Produits / Stocks
    path('produits/',                           views.produits_liste,         name='produits'),
    path('produits/ajouter/',                   views.produit_ajouter,        name='produit_ajouter'),
    path('produits/<int:pk>/modifier/',         views.produit_modifier,       name='produit_modifier'),
    path('produits/<int:pk>/supprimer/',        views.produit_supprimer,      name='produit_supprimer'),
    path('produits/<int:pk>/',                  views.produit_detail,         name='produit_detail'),

    # Ventes
    path('ventes/',                             views.ventes_liste,           name='ventes'),
    path('ventes/nouvelle/',                    views.vente_nouvelle,         name='vente_nouvelle'),
    path('ventes/<int:pk>/',                    views.vente_detail,           name='vente_detail'),
    path('ventes/<int:pk>/facture/',            views.vente_facture_pdf,      name='vente_facture'),

    # Achats
    path('achats/',                             views.achats_liste,           name='achats'),
    path('achats/nouveau/',                     views.achat_nouveau,          name='achat_nouveau'),
    path('achats/<int:pk>/',                    views.achat_detail,           name='achat_detail'),

    # Prêts
    path('prets/',                              views.prets_liste,            name='prets'),
    path('prets/nouveau/',                      views.pret_nouveau,           name='pret_nouveau'),
    path('prets/<int:pk>/retour/',              views.pret_retour,            name='pret_retour'),
    path('prets/<int:pk>/convertir/',           views.pret_convertir,         name='pret_convertir'),

    # Clients
    path('clients/',                            views.clients_liste,          name='clients'),
    path('clients/ajouter/',                    views.client_ajouter,         name='client_ajouter'),

    # Fournisseurs
    path('fournisseurs/',                       views.fournisseurs_liste,     name='fournisseurs'),
    path('fournisseurs/ajouter/',               views.fournisseur_ajouter,    name='fournisseur_ajouter'),

    # Messagerie
    path('messages/',                           views.messages_liste,         name='messages'),
    path('messages/nouveau/',                   views.message_nouveau,        name='message_nouveau'),
    path('messages/<int:pk>/',                  views.message_detail,         name='message_detail'),
    path('messages/<int:pk>/repondre/',         views.message_repondre,       name='message_repondre'),

    # Tâches
    path('taches/',                             views.taches_liste,           name='taches'),
    path('taches/nouvelle/',                    views.tache_nouvelle,         name='tache_nouvelle'),
    path('taches/<int:pk>/statut/',             views.tache_statut,           name='tache_statut'),
    path('taches/<int:pk>/supprimer/',          views.tache_supprimer,        name='tache_supprimer'),

    # Paramètres
    path('parametres/',                         views.parametres_view,        name='parametres'),

    # Exports Excel professionnels
    path('export/stocks/',                      views.export_stocks_excel,    name='export_stocks'),
    path('export/ventes/',                      views.export_ventes_excel,    name='export_ventes'),
    path('export/achats/',                      views.export_achats_excel,    name='export_achats'),
    path('export/benefices/',                   views.export_benefices_excel, name='export_benefices'),

    # API JSON
    path('api/stats/dashboard/',               views.api_stats_dashboard,    name='api_stats_dashboard'),
    path('api/stats/ventes/',                  views.api_stats_ventes,       name='api_stats_ventes'),
    path('api/produits/search/',               views.api_produits_search,    name='api_produits_search'),
]
