from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from decimal import Decimal


# ─── RÔLES & PROFIL ──────────────────────────────────────────────────────────

class Profil(models.Model):
    ROLE_CHOICES = [
        ('admin',    'Administrateur'),
        ('dg',       'Directeur Général / Président'),
        ('vendeur',  'Vendeur'),
    ]
    user      = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profil')
    role      = models.CharField(max_length=20, choices=ROLE_CHOICES, default='vendeur')
    telephone = models.CharField(max_length=20, blank=True)
    avatar    = models.ImageField(upload_to='avatars/', blank=True, null=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} — {self.get_role_display()}"

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_dg(self):
        return self.role == 'dg'

    @property
    def is_vendeur(self):
        return self.role == 'vendeur'


# ─── PARAMÈTRES BOUTIQUE ──────────────────────────────────────────────────────

class Parametres(models.Model):
    FORMAT_DATE_CHOICES = [
        ('d/m/Y',   'JJ/MM/AAAA'),
        ('Y-m-d',   'AAAA-MM-JJ'),
        ('d-m-Y',   'JJ-MM-AAAA'),
        ('d M Y',   'JJ Mois AAAA'),
    ]
    LANGUE_CHOICES = [
        ('fr', 'Français'),
        ('en', 'English'),
    ]
    THEME_CHOICES = [
        ('gold',   'Or & Sombre (défaut)'),
        ('blue',   'Bleu Professionnel'),
        ('green',  'Vert Nature'),
        ('purple', 'Violet Élégant'),
    ]

    # Infos boutique
    nom_boutique     = models.CharField(max_length=200, default='Fall Textile')
    slogan           = models.CharField(max_length=300, blank=True)
    adresse          = models.TextField(blank=True)
    telephone        = models.CharField(max_length=20, blank=True)
    email            = models.EmailField(blank=True)
    logo             = models.ImageField(upload_to='boutique/', blank=True, null=True)

    # Finances
    devise           = models.CharField(max_length=10, default='FCFA')
    tva_taux         = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    stock_alerte_defaut = models.DecimalField(max_digits=8, decimal_places=2, default=5)

    # Affichage
    theme_couleur    = models.CharField(max_length=20, choices=THEME_CHOICES, default='gold')
    format_date      = models.CharField(max_length=20, choices=FORMAT_DATE_CHOICES, default='d/m/Y')
    langue           = models.CharField(max_length=5,  choices=LANGUE_CHOICES, default='fr')
    sidebar_collapsed = models.BooleanField(default=False)

    # Email SMTP
    smtp_host        = models.CharField(max_length=200, blank=True, default='smtp.gmail.com')
    smtp_port        = models.IntegerField(default=587)
    smtp_user        = models.CharField(max_length=200, blank=True)
    smtp_password    = models.CharField(max_length=200, blank=True)
    smtp_use_tls     = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Paramètres"

    def __str__(self):
        return f"Paramètres — {self.nom_boutique}"

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


# ─── THÈMES CSS ───────────────────────────────────────────────────────────────

THEMES = {
    'gold': {
        'primary': '#C8A96E', 'primary_dark': '#8B6914', 'primary_light': '#E8D5A3',
        'bg_deep': '#1A1612', 'bg_warm': '#2C2418',
    },
    'blue': {
        'primary': '#2A6ABA', 'primary_dark': '#1A4A8A', 'primary_light': '#B8D4F4',
        'bg_deep': '#0F1C2E', 'bg_warm': '#1A2E46',
    },
    'green': {
        'primary': '#2D9A6A', 'primary_dark': '#1A6B46', 'primary_light': '#B8EDD8',
        'bg_deep': '#0F1F17', 'bg_warm': '#1A3228',
    },
    'purple': {
        'primary': '#8B5CF6', 'primary_dark': '#6D3FD8', 'primary_light': '#DDD6FE',
        'bg_deep': '#1A1228', 'bg_warm': '#271B3C',
    },
}


# ─── FOURNISSEUR ─────────────────────────────────────────────────────────────

class Fournisseur(models.Model):
    nom       = models.CharField(max_length=200)
    telephone = models.CharField(max_length=20, blank=True)
    email     = models.EmailField(blank=True)
    adresse   = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Fournisseur"
        ordering = ['nom']

    def __str__(self):
        return self.nom


# ─── PRODUIT ──────────────────────────────────────────────────────────────────

class Produit(models.Model):
    GENRE_CHOICES   = [('H', 'Homme'), ('F', 'Femme'), ('HF', 'Homme & Femme')]
    MATIERE_CHOICES = [
        ('bazin', 'Bazin'), ('wax', 'Wax / Holland'), ('soie', 'Soie'),
        ('coton', 'Coton'), ('kente', 'Kente'), ('gabardine', 'Gabardine'),
        ('lin', 'Lin'), ('dentelle', 'Dentelle'), ('autre', 'Autre'),
    ]

    nom            = models.CharField(max_length=200)
    reference      = models.CharField(max_length=50, unique=True, blank=True)
    genre          = models.CharField(max_length=5,  choices=GENRE_CHOICES, default='HF')
    matiere        = models.CharField(max_length=50, choices=MATIERE_CHOICES, default='autre')
    couleur        = models.CharField(max_length=100, blank=True)
    laize          = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('1.50'),
                                          validators=[MinValueValidator(Decimal('0.01'))])
    prix_achat     = models.DecimalField(max_digits=10, decimal_places=0, default=0,
                                          validators=[MinValueValidator(Decimal('0'))],
                                          help_text="Prix d'achat au mètre (FCFA)")
    prix_vente     = models.DecimalField(max_digits=10, decimal_places=0,
                                          validators=[MinValueValidator(Decimal('0'))],
                                          help_text="Prix de vente au mètre (FCFA)")
    stock_metres   = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                          validators=[MinValueValidator(Decimal('0'))])
    stock_alerte   = models.DecimalField(max_digits=8,  decimal_places=2, default=Decimal('5.00'))
    description    = models.TextField(blank=True)
    actif          = models.BooleanField(default=True)
    fournisseur    = models.ForeignKey(Fournisseur, on_delete=models.SET_NULL,
                                        null=True, blank=True, related_name='produits')
    created_at     = models.DateTimeField(auto_now_add=True)
    updated_at     = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Produit"
        ordering = ['nom']

    def __str__(self):
        return f"{self.nom} ({self.get_genre_display()})"

    def save(self, *args, **kwargs):
        if not self.reference:
            import random, string
            self.reference = 'FT-' + ''.join(random.choices(string.digits, k=5))
        super().save(*args, **kwargs)

    @property
    def benefice_metre(self):
        return self.prix_vente - self.prix_achat

    @property
    def marge_pct(self):
        if self.prix_achat > 0:
            return round((self.benefice_metre / self.prix_achat) * 100, 1)
        return 0

    @property
    def stock_critique(self):
        return self.stock_metres <= self.stock_alerte

    @property
    def valeur_stock_achat(self):
        return self.stock_metres * self.prix_achat

    @property
    def valeur_stock_vente(self):
        return self.stock_metres * self.prix_vente

    @property
    def benefice_stock_potentiel(self):
        return self.valeur_stock_vente - self.valeur_stock_achat


# ─── CLIENT ───────────────────────────────────────────────────────────────────

class Client(models.Model):
    nom        = models.CharField(max_length=200)
    telephone  = models.CharField(max_length=20, blank=True)
    email      = models.EmailField(blank=True)
    adresse    = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Client"
        ordering = ['nom']

    def __str__(self):
        return self.nom


# ─── ACHAT ────────────────────────────────────────────────────────────────────

class Achat(models.Model):
    numero      = models.CharField(max_length=30, unique=True, blank=True)
    fournisseur = models.ForeignKey(Fournisseur, on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name='achats')
    date        = models.DateField()
    notes       = models.TextField(blank=True)
    created_by  = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Achat"
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"Achat {self.numero}"

    def save(self, *args, **kwargs):
        if not self.numero:
            from datetime import date
            count = Achat.objects.count() + 1
            self.numero = f"ACH-{date.today().strftime('%Y%m')}-{count:04d}"
        super().save(*args, **kwargs)

    @property
    def montant_total(self):
        return sum(l.montant_total for l in self.lignes.all())


class LigneAchat(models.Model):
    achat            = models.ForeignKey(Achat, on_delete=models.CASCADE, related_name='lignes')
    produit          = models.ForeignKey(Produit, on_delete=models.CASCADE)
    metres           = models.DecimalField(max_digits=10, decimal_places=2,
                                            validators=[MinValueValidator(Decimal('0.01'))])
    prix_metre_achat = models.DecimalField(max_digits=10, decimal_places=0)

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new:
            self.produit.stock_metres += self.metres
            self.produit.prix_achat = self.prix_metre_achat
            self.produit.save(update_fields=['stock_metres', 'prix_achat', 'updated_at'])

    @property
    def montant_total(self):
        return self.metres * self.prix_metre_achat

    @property
    def benefice_potentiel(self):
        return self.metres * (self.produit.prix_vente - self.prix_metre_achat)


# ─── VENTE ────────────────────────────────────────────────────────────────────

class Vente(models.Model):
    STATUT_CHOICES   = [('payee', 'Payée'), ('partielle', 'Paiement partiel'), ('impayee', 'Impayée')]
    PAIEMENT_CHOICES = [
        ('especes', 'Espèces'), ('mobile', 'Mobile Money'),
        ('virement', 'Virement'), ('cheque', 'Chèque'),
    ]

    numero           = models.CharField(max_length=30, unique=True, blank=True)
    client           = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True)
    nom_client_libre = models.CharField(max_length=200, blank=True)
    date             = models.DateTimeField(auto_now_add=True)
    statut           = models.CharField(max_length=20, choices=STATUT_CHOICES, default='payee')
    mode_paiement    = models.CharField(max_length=20, choices=PAIEMENT_CHOICES, default='especes')
    remise           = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    notes            = models.TextField(blank=True)
    vendu_par        = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    facture_pdf      = models.FileField(upload_to='factures/', blank=True, null=True)

    class Meta:
        verbose_name = "Vente"
        ordering = ['-date']

    def __str__(self):
        return f"Vente {self.numero}"

    def save(self, *args, **kwargs):
        if not self.numero:
            from datetime import date
            count = Vente.objects.count() + 1
            self.numero = f"VTE-{date.today().strftime('%Y%m%d')}-{count:04d}"
        super().save(*args, **kwargs)

    @property
    def nom_client_affiche(self):
        if self.client:
            return self.client.nom
        return self.nom_client_libre or "Client anonyme"

    @property
    def sous_total(self):
        return sum(l.montant_total for l in self.lignes.all())

    @property
    def montant_remise(self):
        return self.sous_total * (self.remise / 100)

    @property
    def montant_total(self):
        return self.sous_total - self.montant_remise

    @property
    def benefice_total(self):
        return sum(l.benefice for l in self.lignes.all())

    @property
    def cout_total(self):
        return sum(l.cout for l in self.lignes.all())


class LigneVente(models.Model):
    vente            = models.ForeignKey(Vente, on_delete=models.CASCADE, related_name='lignes')
    produit          = models.ForeignKey(Produit, on_delete=models.CASCADE)
    metres           = models.DecimalField(max_digits=10, decimal_places=2,
                                            validators=[MinValueValidator(Decimal('0.01'))])
    prix_metre_vente = models.DecimalField(max_digits=10, decimal_places=0)
    prix_metre_achat = models.DecimalField(max_digits=10, decimal_places=0, default=0)

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        if is_new:
            self.prix_metre_achat = self.produit.prix_achat
        super().save(*args, **kwargs)
        if is_new:
            self.produit.stock_metres = max(0, self.produit.stock_metres - self.metres)
            self.produit.save(update_fields=['stock_metres', 'updated_at'])

    @property
    def montant_total(self):
        return self.metres * self.prix_metre_vente

    @property
    def cout(self):
        return self.metres * self.prix_metre_achat

    @property
    def benefice(self):
        return self.montant_total - self.cout

    @property
    def marge_pct(self):
        if self.cout > 0:
            return round((self.benefice / self.cout) * 100, 1)
        return 0


# ─── PRÊT ─────────────────────────────────────────────────────────────────────

class Pret(models.Model):
    STATUT_CHOICES = [
        ('en_cours', 'En cours'), ('retourne', 'Retourné'),
        ('converti', 'Converti en vente'), ('perdu', 'Perdu'),
    ]

    numero               = models.CharField(max_length=30, unique=True, blank=True)
    client               = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True)
    nom_client_libre     = models.CharField(max_length=200, blank=True)
    produit              = models.ForeignKey(Produit, on_delete=models.CASCADE)
    metres               = models.DecimalField(max_digits=10, decimal_places=2,
                                                validators=[MinValueValidator(Decimal('0.01'))])
    date_sortie          = models.DateField()
    date_retour_prevue   = models.DateField()
    date_retour_effective = models.DateField(null=True, blank=True)
    statut               = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_cours')
    vente_liee           = models.OneToOneField(Vente, on_delete=models.SET_NULL,
                                                 null=True, blank=True, related_name='pret_origine')
    notes                = models.TextField(blank=True)
    cree_par             = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at           = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Prêt"
        ordering = ['-created_at']

    def __str__(self):
        return f"Prêt {self.numero}"

    def save(self, *args, **kwargs):
        if not self.numero:
            from datetime import date
            count = Pret.objects.count() + 1
            self.numero = f"PRT-{date.today().strftime('%Y%m')}-{count:04d}"
        super().save(*args, **kwargs)

    @property
    def nom_client_affiche(self):
        if self.client:
            return self.client.nom
        return self.nom_client_libre or "Client anonyme"

    @property
    def en_retard(self):
        from datetime import date
        return self.statut == 'en_cours' and self.date_retour_prevue < date.today()

    @property
    def jours_retard(self):
        from datetime import date
        if self.en_retard:
            return (date.today() - self.date_retour_prevue).days
        return 0


# ─── MESSAGERIE INTERNE & EMAIL ───────────────────────────────────────────────

class Message(models.Model):
    TYPE_CHOICES = [
        ('interne', 'Message interne'),
        ('email',   'Email externe'),
    ]
    STATUT_CHOICES = [
        ('envoye',  'Envoyé'),
        ('recu',    'Reçu'),
        ('brouillon', 'Brouillon'),
    ]

    expediteur    = models.ForeignKey(User, on_delete=models.CASCADE, related_name='messages_envoyes')
    destinataires = models.ManyToManyField(User, related_name='messages_recus', blank=True)
    email_externe = models.EmailField(blank=True, help_text="Email externe si hors système")
    sujet         = models.CharField(max_length=300)
    corps         = models.TextField()
    type_message  = models.CharField(max_length=20, choices=TYPE_CHOICES, default='interne')
    statut        = models.CharField(max_length=20, choices=STATUT_CHOICES, default='envoye')
    lu            = models.BooleanField(default=False)
    parent        = models.ForeignKey('self', on_delete=models.SET_NULL,
                                       null=True, blank=True, related_name='reponses')
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Message"
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.get_type_message_display()}] {self.sujet}"


class MessageLu(models.Model):
    """Suivi de lecture par destinataire"""
    message    = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='lectures')
    utilisateur = models.ForeignKey(User, on_delete=models.CASCADE)
    lu_le      = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('message', 'utilisateur')


# ─── TÂCHES ───────────────────────────────────────────────────────────────────

class Tache(models.Model):
    PRIORITE_CHOICES = [
        ('basse',   'Basse'),
        ('normale', 'Normale'),
        ('haute',   'Haute'),
        ('urgente', 'Urgente'),
    ]
    STATUT_CHOICES = [
        ('todo',        'À faire'),
        ('en_cours',    'En cours'),
        ('terminee',    'Terminée'),
        ('annulee',     'Annulée'),
    ]

    titre       = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    assigne_a   = models.ForeignKey(User, on_delete=models.CASCADE, related_name='taches_assignees')
    cree_par    = models.ForeignKey(User, on_delete=models.CASCADE, related_name='taches_creees')
    priorite    = models.CharField(max_length=20, choices=PRIORITE_CHOICES, default='normale')
    statut      = models.CharField(max_length=20, choices=STATUT_CHOICES, default='todo')
    echeance    = models.DateField(null=True, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Tâche"
        ordering = ['-created_at']

    def __str__(self):
        return self.titre

    @property
    def en_retard(self):
        from datetime import date
        return self.echeance and self.statut not in ('terminee', 'annulee') and self.echeance < date.today()


# ─── MOUVEMENT STOCK ──────────────────────────────────────────────────────────

class MouvementStock(models.Model):
    TYPE_CHOICES = [
        ('entree_achat',  'Entrée — Achat'),
        ('sortie_vente',  'Sortie — Vente'),
        ('sortie_pret',   'Sortie — Prêt'),
        ('retour_pret',   'Retour — Prêt'),
        ('ajustement',    'Ajustement manuel'),
    ]

    produit         = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name='mouvements')
    type_mouvement  = models.CharField(max_length=30, choices=TYPE_CHOICES)
    quantite        = models.DecimalField(max_digits=10, decimal_places=2)
    stock_avant     = models.DecimalField(max_digits=10, decimal_places=2)
    stock_apres     = models.DecimalField(max_digits=10, decimal_places=2)
    reference_doc   = models.CharField(max_length=50, blank=True)
    notes           = models.TextField(blank=True)
    cree_par        = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at      = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Mouvement de stock"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_type_mouvement_display()} — {self.produit.nom} ({self.quantite}m)"
