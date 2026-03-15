from django.contrib import admin
from .models import (Produit, Vente, LigneVente, Achat, LigneAchat,
                     Pret, Client, Fournisseur, MouvementStock,
                     Message, Tache, Parametres, Profil)

admin.site.site_header = "Fall Textile — Administration"
admin.site.site_title  = "Fall Textile"
admin.site.index_title = "Gestion de la boutique"

class LigneVenteInline(admin.TabularInline):
    model = LigneVente
    extra = 0
    readonly_fields = ['prix_metre_achat']

class LigneAchatInline(admin.TabularInline):
    model = LigneAchat
    extra = 0

@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display  = ['reference', 'nom', 'genre', 'matiere', 'prix_achat', 'prix_vente',
                     'benefice_metre', 'stock_metres', 'stock_critique']
    list_filter   = ['genre', 'matiere', 'actif']
    search_fields = ['nom', 'reference', 'couleur']

@admin.register(Vente)
class VenteAdmin(admin.ModelAdmin):
    list_display = ['numero', 'date', 'nom_client_affiche', 'montant_total', 'benefice_total', 'statut']
    list_filter  = ['statut', 'mode_paiement']
    inlines      = [LigneVenteInline]

@admin.register(Achat)
class AchatAdmin(admin.ModelAdmin):
    list_display = ['numero', 'date', 'fournisseur', 'montant_total']
    inlines      = [LigneAchatInline]

@admin.register(Pret)
class PretAdmin(admin.ModelAdmin):
    list_display = ['numero', 'nom_client_affiche', 'produit', 'metres',
                    'date_retour_prevue', 'statut', 'en_retard']
    list_filter  = ['statut']

@admin.register(Tache)
class TacheAdmin(admin.ModelAdmin):
    list_display = ['titre', 'assigne_a', 'priorite', 'statut', 'echeance', 'en_retard']
    list_filter  = ['statut', 'priorite']

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['sujet', 'expediteur', 'type_message', 'created_at']

@admin.register(Parametres)
class ParametresAdmin(admin.ModelAdmin):
    list_display = ['nom_boutique', 'devise', 'theme_couleur', 'format_date']

admin.site.register(Client)
admin.site.register(Fournisseur)
admin.site.register(MouvementStock)
admin.site.register(Profil)
