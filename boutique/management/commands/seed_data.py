from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from boutique.models import Produit, Fournisseur, Client, Parametres, Profil
from decimal import Decimal


class Command(BaseCommand):
    help = 'Charge les données initiales de démonstration Fall Textile'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS('\n🧵 Chargement des données Fall Textile...\n'))

        # Paramètres
        params = Parametres.get()
        params.nom_boutique = 'Fall Textile'
        params.slogan = 'Votre spécialiste du tissu de qualité'
        params.adresse = 'Marché Sandaga, Dakar, Sénégal'
        params.telephone = '+221 77 000 00 00'
        params.email = 'contact@falltextile.sn'
        params.devise = 'FCFA'
        params.save()
        self.stdout.write('  ✓ Paramètres configurés')

        # Utilisateurs
        if not User.objects.filter(username='admin').exists():
            u = User.objects.create_superuser('admin', 'admin@falltextile.sn', 'admin123',
                                               first_name='Administrateur', last_name='Fall')
            Profil.objects.create(user=u, role='admin', telephone='+221 77 000 00 00')
            self.stdout.write('  ✓ Admin créé       → admin / admin123')

        if not User.objects.filter(username='dg').exists():
            u = User.objects.create_user('dg', 'dg@falltextile.sn', 'dg123',
                                          first_name='Mamadou', last_name='Fall')
            Profil.objects.create(user=u, role='dg', telephone='+221 77 111 22 33')
            self.stdout.write('  ✓ DG créé          → dg / dg123')

        if not User.objects.filter(username='vendeur1').exists():
            u = User.objects.create_user('vendeur1', 'vendeur1@falltextile.sn', 'vendeur123',
                                          first_name='Fatou', last_name='Diop')
            Profil.objects.create(user=u, role='vendeur', telephone='+221 70 111 22 33')
            self.stdout.write('  ✓ Vendeur créé     → vendeur1 / vendeur123')

        if not User.objects.filter(username='vendeur2').exists():
            u = User.objects.create_user('vendeur2', 'vendeur2@falltextile.sn', 'vendeur123',
                                          first_name='Awa', last_name='Sall')
            Profil.objects.create(user=u, role='vendeur', telephone='+221 76 444 55 66')
            self.stdout.write('  ✓ Vendeur créé     → vendeur2 / vendeur123')

        # Fournisseurs
        fournisseurs = [
            ('Texaco Dakar', '+221 33 821 00 00', 'contact@texaco-dakar.sn'),
            ('Marché HLM Tissus', '+221 77 500 12 34', ''),
            ('Import Tissu Chine', '+221 33 889 55 66', 'import@tissuchine.com'),
            ('Couture Sahel', '+221 76 234 56 78', ''),
        ]
        for nom, tel, email in fournisseurs:
            f, c = Fournisseur.objects.get_or_create(nom=nom, defaults={'telephone': tel, 'email': email})
            if c:
                self.stdout.write(f'  + Fournisseur : {nom}')

        # Clients
        clients = [
            ('Aminata Diallo', '+221 77 123 45 67', 'aminata@gmail.com'),
            ('Ousmane Ba', '+221 70 987 65 43', ''),
            ('Mariama Ndiaye', '+221 78 456 78 90', 'mariama@hotmail.com'),
            ('Ibrahima Sow', '+221 77 333 22 11', ''),
            ('Awa Fall', '+221 76 555 44 33', 'awafall@gmail.com'),
            ('Modou Diop', '+221 70 111 22 33', ''),
        ]
        for nom, tel, email in clients:
            Client.objects.get_or_create(nom=nom, defaults={'telephone': tel, 'email': email})

        # Produits (avec prix achat ET vente)
        f1 = Fournisseur.objects.filter(nom='Texaco Dakar').first()
        f2 = Fournisseur.objects.filter(nom='Marché HLM Tissus').first()
        produits = [
            ('Bazin brodé doré',         'F',  'bazin',     'Doré',          '1.50', '5500', '8500',  '48.50', '10', f1),
            ('Bazin riche bleu roi',     'H',  'bazin',     'Bleu roi',      '1.50', '4800', '7500',  '32.00', '8',  f1),
            ('Wax Holland floral',       'F',  'wax',       'Multicolore',   '1.20', '2800', '4500',  '72.00', '15', f2),
            ('Wax Ankara géométrique',   'HF', 'wax',       'Orange & noir', '1.20', '2200', '3800',  '55.50', '12', f2),
            ('Soie naturelle crème',     'F',  'soie',      'Crème',         '1.40', '8000', '12000', '8.25',  '5',  f1),
            ('Kente traditionnel',       'HF', 'kente',     'Or & vert',     '1.10', '10000','15000', '3.75',  '3',  f2),
            ('Gabardine noire homme',    'H',  'gabardine', 'Noir',          '1.50', '2000', '3500',  '55.00', '10', f2),
            ('Gabardine marine',         'H',  'gabardine', 'Marine',        '1.50', '2000', '3500',  '40.00', '10', f2),
            ('Coton imprimé batik',      'F',  'coton',     'Bleu & blanc',  '1.20', '1500', '2800',  '88.00', '20', f2),
            ('Lin naturel écru',         'HF', 'lin',       'Écru',          '1.40', '3200', '5500',  '25.50', '8',  f1),
            ('Dentelle blanche',         'F',  'dentelle',  'Blanc',         '1.30', '5500', '9000',  '12.00', '5',  f1),
            ('Bazin riche ivoire',       'F',  'bazin',     'Ivoire',        '1.50', '5000', '8000',  '22.00', '8',  f1),
        ]
        for nom, genre, matiere, couleur, laize, pa, pv, stock, alerte, fourn in produits:
            p, c = Produit.objects.get_or_create(nom=nom, defaults={
                'genre': genre, 'matiere': matiere, 'couleur': couleur,
                'laize': Decimal(laize), 'prix_achat': Decimal(pa), 'prix_vente': Decimal(pv),
                'stock_metres': Decimal(stock), 'stock_alerte': Decimal(alerte),
                'fournisseur': fourn,
            })
            if c:
                self.stdout.write(f'  + Produit : {nom} — achat {pa} / vente {pv} FCFA')

        self.stdout.write(self.style.SUCCESS('\n✅ Données chargées avec succès !\n'))
        self.stdout.write('  → http://127.0.0.1:8000           (admin / admin123)')
        self.stdout.write('  → http://127.0.0.1:8000           (dg / dg123)')
        self.stdout.write('  → http://127.0.0.1:8000           (vendeur1 / vendeur123)')
        self.stdout.write('  → http://127.0.0.1:8000/admin/    (interface admin)\n')
