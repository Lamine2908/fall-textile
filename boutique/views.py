from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages as django_messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Sum, Count, Q
from datetime import date, timedelta
from decimal import Decimal
import json

from .models import (Produit, Vente, LigneVente, Achat, LigneAchat,
                     Pret, Client, Fournisseur, MouvementStock,
                     Message, MessageLu, Tache, Parametres)
from .decorators import admin_only, dg_or_admin, vendeur_or_above


# ─── DASHBOARD ────────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    today = date.today()
    debut_mois = today.replace(day=1)

    ventes_mois   = list(Vente.objects.filter(date__date__gte=debut_mois))
    ca_mois       = sum(v.montant_total for v in ventes_mois)
    benefice_mois = sum(v.benefice_total for v in ventes_mois)
    metres_vendus = LigneVente.objects.filter(
        vente__date__date__gte=debut_mois).aggregate(t=Sum('metres'))['t'] or 0
    stock_total   = Produit.objects.filter(actif=True).aggregate(
        t=Sum('stock_metres'))['t'] or 0
    prets_actifs  = list(Pret.objects.filter(statut='en_cours').select_related('produit', 'client'))
    prets_retard  = sum(1 for p in prets_actifs if p.en_retard)
    produits_alerte = [p for p in Produit.objects.filter(actif=True) if p.stock_critique]

    # Évolution vs mois précédent
    debut_prec = (debut_mois - timedelta(days=1)).replace(day=1)
    fin_prec   = debut_mois - timedelta(days=1)
    ca_prec    = sum(v.montant_total for v in
                     Vente.objects.filter(date__date__gte=debut_prec, date__date__lte=fin_prec))
    evol_ca    = round(((ca_mois - ca_prec) / ca_prec) * 100, 1) if ca_prec > 0 else 0

    dernieres_ventes = Vente.objects.prefetch_related('lignes').order_by('-date')[:5]

    # Tâches de l'utilisateur
    mes_taches = Tache.objects.filter(
        assigne_a=request.user, statut__in=['todo', 'en_cours']).order_by('echeance')[:5]

    context = {
        'page': 'dashboard',
        'ca_mois': int(ca_mois),
        'benefice_mois': int(benefice_mois),
        'metres_vendus': float(metres_vendus),
        'stock_total': float(stock_total),
        'prets_en_cours': len(prets_actifs),
        'prets_retard': prets_retard,
        'evol_ca': evol_ca,
        'nb_alertes': len(produits_alerte),
        'produits_alerte': produits_alerte[:3],
        'dernieres_ventes': dernieres_ventes,
        'prets_actifs': prets_actifs[:7],
        'mes_taches': mes_taches,
    }
    return render(request, 'boutique/dashboard.html', context)


# ─── PRODUITS ─────────────────────────────────────────────────────────────────

@login_required
def produits_liste(request):
    q      = request.GET.get('q', '')
    genre  = request.GET.get('genre', '')
    alerte = request.GET.get('alerte', '')
    qs     = Produit.objects.filter(actif=True)
    if q:
        qs = qs.filter(Q(nom__icontains=q) | Q(reference__icontains=q) | Q(couleur__icontains=q))
    if genre:
        qs = qs.filter(genre=genre)
    qs = list(qs.order_by('nom'))
    if alerte == '1':
        qs = [p for p in qs if p.stock_critique]
    total_valeur_achat  = sum(p.valeur_stock_achat for p in qs)
    total_valeur_vente  = sum(p.valeur_stock_vente for p in qs)
    total_benefice_pot  = sum(p.benefice_stock_potentiel for p in qs)
    return render(request, 'boutique/produits.html', {
        'page': 'stocks', 'produits': qs, 'q': q, 'genre': genre, 'alerte': alerte,
        'total_valeur_achat': int(total_valeur_achat),
        'total_valeur_vente': int(total_valeur_vente),
        'total_benefice_pot': int(total_benefice_pot),
    })


@login_required
def produit_detail(request, pk):
    produit    = get_object_or_404(Produit, pk=pk)
    mouvements = produit.mouvements.order_by('-created_at')[:30]
    return render(request, 'boutique/produit_detail.html',
                  {'page': 'stocks', 'produit': produit, 'mouvements': mouvements})


@login_required
def produit_ajouter(request):
    if request.method == 'POST':
        try:
            p = Produit(
                nom=request.POST['nom'], genre=request.POST['genre'],
                matiere=request.POST['matiere'], couleur=request.POST.get('couleur', ''),
                laize=Decimal(request.POST.get('laize', '1.5')),
                prix_achat=Decimal(request.POST.get('prix_achat', '0')),
                prix_vente=Decimal(request.POST['prix_vente']),
                stock_metres=Decimal(request.POST.get('stock_metres', '0')),
                stock_alerte=Decimal(request.POST.get('stock_alerte', '5')),
                description=request.POST.get('description', ''),
            )
            if request.POST.get('fournisseur'):
                p.fournisseur_id = request.POST['fournisseur']
            p.save()
            django_messages.success(request, f"Produit «{p.nom}» ajouté.")
            return redirect('boutique:produits')
        except Exception as e:
            django_messages.error(request, f"Erreur : {e}")
    fournisseurs = Fournisseur.objects.order_by('nom')
    return render(request, 'boutique/produit_form.html',
                  {'page': 'stocks', 'action': 'Ajouter', 'produit': None,
                   'fournisseurs': fournisseurs})


@login_required
def produit_modifier(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    if request.method == 'POST':
        try:
            produit.nom         = request.POST['nom']
            produit.genre       = request.POST['genre']
            produit.matiere     = request.POST['matiere']
            produit.couleur     = request.POST.get('couleur', '')
            produit.laize       = Decimal(request.POST.get('laize', '1.5'))
            produit.prix_achat  = Decimal(request.POST.get('prix_achat', '0'))
            produit.prix_vente  = Decimal(request.POST['prix_vente'])
            produit.stock_alerte = Decimal(request.POST.get('stock_alerte', '5'))
            produit.description = request.POST.get('description', '')
            if request.POST.get('fournisseur'):
                produit.fournisseur_id = request.POST['fournisseur']
            produit.save()
            django_messages.success(request, f"Produit «{produit.nom}» modifié.")
            return redirect('boutique:produits')
        except Exception as e:
            django_messages.error(request, f"Erreur : {e}")
    fournisseurs = Fournisseur.objects.order_by('nom')
    return render(request, 'boutique/produit_form.html',
                  {'page': 'stocks', 'action': 'Modifier', 'produit': produit,
                   'fournisseurs': fournisseurs})


@login_required
@admin_only
def produit_supprimer(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    if request.method == 'POST':
        produit.actif = False
        produit.save()
        django_messages.success(request, f"Produit «{produit.nom}» archivé.")
    return redirect('boutique:produits')


# ─── VENTES ───────────────────────────────────────────────────────────────────

@login_required
def ventes_liste(request):
    qs = Vente.objects.prefetch_related('lignes').order_by('-date')
    date_debut = request.GET.get('date_debut', '')
    date_fin   = request.GET.get('date_fin', '')
    if date_debut:
        qs = qs.filter(date__date__gte=date_debut)
    if date_fin:
        qs = qs.filter(date__date__lte=date_fin)
    ventes = list(qs)
    return render(request, 'boutique/ventes.html', {
        'page': 'ventes', 'ventes': ventes,
        'ca_total': int(sum(v.montant_total for v in ventes)),
        'benefice_total': int(sum(v.benefice_total for v in ventes)),
        'date_debut': date_debut, 'date_fin': date_fin,
    })


@login_required
def vente_nouvelle(request):
    if request.method == 'POST':
        try:
            data  = json.loads(request.body)
            vente = Vente(
                nom_client_libre=data.get('client', ''),
                mode_paiement=data.get('mode_paiement', 'especes'),
                remise=Decimal(str(data.get('remise', '0'))),
                notes=data.get('notes', ''),
                vendu_par=request.user,
            )
            if data.get('client_id'):
                vente.client_id = data['client_id']
            vente.save()
            for l in data.get('lignes', []):
                produit = Produit.objects.get(pk=l['produit_id'])
                metres  = Decimal(str(l['metres']))
                if produit.stock_metres < metres:
                    vente.delete()
                    return JsonResponse({'success': False,
                        'error': f"Stock insuffisant pour {produit.nom} ({produit.stock_metres}m dispo)"})
                LigneVente.objects.create(
                    vente=vente, produit=produit,
                    metres=metres, prix_metre_vente=Decimal(str(l['prix_metre'])),
                )
            return JsonResponse({'success': True, 'vente_id': vente.pk, 'numero': vente.numero})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})

    produits = Produit.objects.filter(actif=True, stock_metres__gt=0).order_by('nom')
    clients  = Client.objects.order_by('nom')
    return render(request, 'boutique/vente_caisse.html',
                  {'page': 'ventes', 'produits': produits, 'clients': clients})


@login_required
def vente_detail(request, pk):
    vente = get_object_or_404(Vente, pk=pk)
    return render(request, 'boutique/vente_detail.html', {'page': 'ventes', 'vente': vente})


@login_required
def vente_facture_pdf(request, pk):
    vente = get_object_or_404(Vente, pk=pk)
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
        from reportlab.lib import colors
        from reportlab.lib.units import cm
        import io

        params = Parametres.get()
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4,
                                 topMargin=2*cm, bottomMargin=2*cm,
                                 leftMargin=2*cm, rightMargin=2*cm)
        styles = getSampleStyleSheet()
        gold   = colors.HexColor('#C8A96E')
        deep   = colors.HexColor('#1A1612')
        muted  = colors.HexColor('#6B5E4A')
        story  = []

        story.append(Paragraph(params.nom_boutique,
            ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=24, textColor=deep)))
        if params.slogan:
            story.append(Paragraph(params.slogan,
                ParagraphStyle('sl', fontName='Helvetica', fontSize=11, textColor=muted)))
        story.append(Spacer(1, 0.3*cm))
        story.append(HRFlowable(width="100%", thickness=2, color=gold))
        story.append(Spacer(1, 0.4*cm))

        info = [
            ['FACTURE', vente.numero],
            ['Date', vente.date.strftime('%d/%m/%Y à %H:%M')],
            ['Client', vente.nom_client_affiche],
            ['Paiement', vente.get_mode_paiement_display()],
            ['Statut', vente.get_statut_display()],
        ]
        t = Table(info, colWidths=[4*cm, 12*cm])
        t.setStyle(TableStyle([
            ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('TEXTCOLOR', (0,0), (0,-1), muted),
            ('ROWBACKGROUNDS', (0,0), (-1,-1), [colors.HexColor('#F7F3EC'), colors.white]),
            ('GRID', (0,0), (-1,-1), 0.3, colors.HexColor('#E8D5A3')),
            ('PADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(t)
        story.append(Spacer(1, 0.5*cm))

        lignes_data = [['Produit', 'Genre', 'Mètres', 'Prix/m', 'Total']]
        for l in vente.lignes.all():
            lignes_data.append([
                l.produit.nom, l.produit.get_genre_display(),
                f"{float(l.metres):.2f} m",
                f"{int(l.prix_metre_vente):,} {params.devise}",
                f"{int(l.montant_total):,} {params.devise}",
            ])
        if vente.remise > 0:
            lignes_data.append(['', '', '', f'Remise {vente.remise}%',
                                  f"-{int(vente.montant_remise):,} {params.devise}"])
        lignes_data.append(['', '', '', 'TOTAL',
                              f"{int(vente.montant_total):,} {params.devise}"])

        tl = Table(lignes_data, colWidths=[6*cm, 3*cm, 2.5*cm, 3*cm, 3.5*cm])
        tl.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), deep),
            ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
            ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTNAME',   (0,-1), (-1,-1), 'Helvetica-Bold'),
            ('FONTSIZE',   (0,0), (-1,-1), 10),
            ('BACKGROUND', (0,-1), (-1,-1), gold),
            ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, colors.HexColor('#F7F3EC')]),
            ('GRID',  (0,0), (-1,-1), 0.3, colors.HexColor('#E8D5A3')),
            ('ALIGN', (2,0), (-1,-1), 'RIGHT'),
            ('PADDING', (0,0), (-1,-1), 7),
        ]))
        story.append(tl)
        story.append(Spacer(1, 1*cm))
        story.append(HRFlowable(width="100%", thickness=1, color=gold))
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph(f"Merci pour votre confiance — {params.nom_boutique}",
            ParagraphStyle('ft', fontName='Helvetica', fontSize=10,
                           textColor=muted, alignment=1)))
        if params.telephone:
            story.append(Paragraph(f"Tél : {params.telephone} | {params.email}",
                ParagraphStyle('ft2', fontName='Helvetica', fontSize=9,
                               textColor=muted, alignment=1)))

        doc.build(story)
        buf.seek(0)
        resp = HttpResponse(buf, content_type='application/pdf')
        resp['Content-Disposition'] = f'inline; filename="facture_{vente.numero}.pdf"'
        return resp
    except ImportError:
        django_messages.error(request, "ReportLab non installé : pip install reportlab")
        return redirect('boutique:vente_detail', pk=pk)


# ─── ACHATS ───────────────────────────────────────────────────────────────────

@login_required
def achats_liste(request):
    achats = Achat.objects.prefetch_related('lignes').select_related('fournisseur').order_by('-date')
    return render(request, 'boutique/achats.html', {'page': 'achats', 'achats': achats,
        'total': int(sum(a.montant_total for a in achats))})


@login_required
def achat_nouveau(request):
    if request.method == 'POST':
        try:
            data   = json.loads(request.body)
            achat  = Achat(date=data['date'], notes=data.get('notes', ''), created_by=request.user)
            if data.get('fournisseur_id'):
                achat.fournisseur_id = data['fournisseur_id']
            achat.save()
            for l in data.get('lignes', []):
                produit = Produit.objects.get(pk=l['produit_id'])
                LigneAchat.objects.create(
                    achat=achat, produit=produit,
                    metres=Decimal(str(l['metres'])),
                    prix_metre_achat=Decimal(str(l['prix_metre'])),
                )
            return JsonResponse({'success': True, 'achat_id': achat.pk, 'numero': achat.numero})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})

    return render(request, 'boutique/achat_form.html', {
        'page': 'achats',
        'produits': Produit.objects.filter(actif=True).order_by('nom'),
        'fournisseurs': Fournisseur.objects.order_by('nom'),
    })


@login_required
def achat_detail(request, pk):
    achat = get_object_or_404(Achat, pk=pk)
    return render(request, 'boutique/achat_detail.html', {'page': 'achats', 'achat': achat})


# ─── PRÊTS ────────────────────────────────────────────────────────────────────

@login_required
def prets_liste(request):
    statut = request.GET.get('statut', 'en_cours')
    qs     = Pret.objects.select_related('produit', 'client').order_by('-created_at')
    if statut:
        qs = qs.filter(statut=statut)
    nb_retard = sum(1 for p in Pret.objects.filter(statut='en_cours') if p.en_retard)
    return render(request, 'boutique/prets.html',
                  {'page': 'prets', 'prets': qs, 'statut': statut, 'nb_retard': nb_retard})


@login_required
def pret_nouveau(request):
    if request.method == 'POST':
        try:
            produit = Produit.objects.get(pk=request.POST['produit'])
            metres  = Decimal(request.POST['metres'])
            if produit.stock_metres < metres:
                django_messages.error(request, f"Stock insuffisant : {produit.stock_metres}m dispo")
                return redirect('boutique:pret_nouveau')
            pret = Pret(
                nom_client_libre=request.POST.get('client_nom', ''),
                produit=produit, metres=metres,
                date_sortie=request.POST['date_sortie'],
                date_retour_prevue=request.POST['date_retour_prevue'],
                notes=request.POST.get('notes', ''),
                cree_par=request.user,
            )
            if request.POST.get('client_id'):
                pret.client_id = request.POST['client_id']
            pret.save()
            produit.stock_metres -= metres
            produit.save(update_fields=['stock_metres', 'updated_at'])
            django_messages.success(request, f"Prêt {pret.numero} enregistré.")
            return redirect('boutique:prets')
        except Exception as e:
            django_messages.error(request, f"Erreur : {e}")

    return render(request, 'boutique/pret_form.html', {
        'page': 'prets',
        'produits': Produit.objects.filter(actif=True, stock_metres__gt=0).order_by('nom'),
        'clients':  Client.objects.order_by('nom'),
        'today':    date.today().isoformat(),
    })


@login_required
def pret_retour(request, pk):
    pret = get_object_or_404(Pret, pk=pk)
    if request.method == 'POST' and pret.statut == 'en_cours':
        pret.statut = 'retourne'
        pret.date_retour_effective = date.today()
        pret.save()
        pret.produit.stock_metres += pret.metres
        pret.produit.save(update_fields=['stock_metres', 'updated_at'])
        django_messages.success(request, f"Retour du prêt {pret.numero} enregistré.")
    return redirect('boutique:prets')


@login_required
def pret_convertir(request, pk):
    pret = get_object_or_404(Pret, pk=pk)
    if request.method == 'POST' and pret.statut == 'en_cours':
        vente = Vente(nom_client_libre=pret.nom_client_affiche,
                      mode_paiement=request.POST.get('mode_paiement', 'especes'),
                      vendu_par=request.user)
        if pret.client:
            vente.client = pret.client
        vente.save()
        LigneVente.objects.create(vente=vente, produit=pret.produit,
                                   metres=pret.metres, prix_metre_vente=pret.produit.prix_vente)
        pret.statut = 'converti'
        pret.date_retour_effective = date.today()
        pret.vente_liee = vente
        pret.save()
        django_messages.success(request, f"Prêt {pret.numero} → Vente {vente.numero}")
        return redirect('boutique:vente_detail', pk=vente.pk)
    return redirect('boutique:prets')


# ─── CLIENTS & FOURNISSEURS ───────────────────────────────────────────────────

@login_required
def clients_liste(request):
    clients = Client.objects.annotate(nb_ventes=Count('vente')).order_by('nom')
    return render(request, 'boutique/clients.html', {'page': 'clients', 'clients': clients})


@login_required
def client_ajouter(request):
    if request.method == 'POST':
        c = Client(nom=request.POST['nom'], telephone=request.POST.get('telephone', ''),
                   email=request.POST.get('email', ''), adresse=request.POST.get('adresse', ''))
        c.save()
        django_messages.success(request, f"Client «{c.nom}» ajouté.")
        return redirect('boutique:clients')
    return render(request, 'boutique/client_form.html', {'page': 'clients'})


@login_required
def fournisseurs_liste(request):
    return render(request, 'boutique/fournisseurs.html',
                  {'page': 'fournisseurs', 'fournisseurs': Fournisseur.objects.order_by('nom')})


@login_required
def fournisseur_ajouter(request):
    if request.method == 'POST':
        f = Fournisseur(nom=request.POST['nom'], telephone=request.POST.get('telephone', ''),
                        email=request.POST.get('email', ''), adresse=request.POST.get('adresse', ''))
        f.save()
        django_messages.success(request, f"Fournisseur «{f.nom}» ajouté.")
        return redirect('boutique:fournisseurs')
    return render(request, 'boutique/fournisseur_form.html', {'page': 'fournisseurs'})


# ─── MESSAGERIE ───────────────────────────────────────────────────────────────

@login_required
def messages_liste(request):
    boite = request.GET.get('boite', 'recus')
    if boite == 'envoyes':
        msgs = Message.objects.filter(expediteur=request.user).order_by('-created_at')
    else:
        msgs = Message.objects.filter(destinataires=request.user).order_by('-created_at')
    lus_ids = MessageLu.objects.filter(utilisateur=request.user).values_list('message_id', flat=True)
    return render(request, 'boutique/messages.html', {
        'page': 'messages', 'msgs': msgs, 'boite': boite, 'lus_ids': list(lus_ids),
    })


@login_required
def message_detail(request, pk):
    msg = get_object_or_404(Message, pk=pk)
    # Marquer comme lu
    MessageLu.objects.get_or_create(message=msg, utilisateur=request.user)
    reponses = msg.reponses.order_by('created_at')
    return render(request, 'boutique/message_detail.html',
                  {'page': 'messages', 'msg': msg, 'reponses': reponses})


@login_required
def message_nouveau(request):
    if request.method == 'POST':
        sujet      = request.POST['sujet']
        corps      = request.POST['corps']
        type_msg   = request.POST.get('type_message', 'interne')
        email_ext  = request.POST.get('email_externe', '')
        dest_ids   = request.POST.getlist('destinataires')

        msg = Message(expediteur=request.user, sujet=sujet, corps=corps,
                      type_message=type_msg, email_externe=email_ext)
        msg.save()
        if dest_ids:
            msg.destinataires.set(User.objects.filter(pk__in=dest_ids))

        # Envoi email externe si demandé
        if type_msg == 'email' and email_ext:
            try:
                from django.core.mail import send_mail
                params = Parametres.get()
                send_mail(sujet, corps, params.smtp_user or 'noreply@falltextile.sn',
                          [email_ext], fail_silently=True)
                django_messages.success(request, f"Email envoyé à {email_ext}")
            except Exception as e:
                django_messages.warning(request, f"Message sauvegardé mais email non envoyé : {e}")
        else:
            django_messages.success(request, "Message envoyé.")
        return redirect('boutique:messages')

    utilisateurs = User.objects.exclude(pk=request.user.pk).order_by('first_name', 'username')
    return render(request, 'boutique/message_form.html',
                  {'page': 'messages', 'utilisateurs': utilisateurs})


@login_required
def message_repondre(request, pk):
    parent = get_object_or_404(Message, pk=pk)
    if request.method == 'POST':
        corps = request.POST['corps']
        rep   = Message(expediteur=request.user,
                        sujet=f"Re: {parent.sujet}", corps=corps,
                        type_message=parent.type_message,
                        parent=parent)
        rep.save()
        rep.destinataires.add(parent.expediteur)
        django_messages.success(request, "Réponse envoyée.")
        return redirect('boutique:message_detail', pk=parent.pk)
    return render(request, 'boutique/message_repondre.html',
                  {'page': 'messages', 'parent': parent})


# ─── TÂCHES ───────────────────────────────────────────────────────────────────

@login_required
def taches_liste(request):
    role = getattr(getattr(request.user, 'profil', None), 'role', 'vendeur')
    if role in ('admin', 'dg'):
        taches = Tache.objects.select_related('assigne_a', 'cree_par').order_by('-created_at')
    else:
        taches = Tache.objects.filter(assigne_a=request.user).order_by('-created_at')
    utilisateurs = User.objects.order_by('first_name', 'username')
    return render(request, 'boutique/taches.html',
                  {'page': 'taches', 'taches': taches, 'utilisateurs': utilisateurs, 'role': role})


@login_required
def tache_nouvelle(request):
    if request.method == 'POST':
        role = getattr(getattr(request.user, 'profil', None), 'role', 'vendeur')
        assigne_id = request.POST.get('assigne_a')
        if role not in ('admin', 'dg'):
            assigne_id = request.user.pk
        tache = Tache(
            titre=request.POST['titre'],
            description=request.POST.get('description', ''),
            assigne_a_id=assigne_id,
            cree_par=request.user,
            priorite=request.POST.get('priorite', 'normale'),
            echeance=request.POST.get('echeance') or None,
        )
        tache.save()
        django_messages.success(request, f"Tâche «{tache.titre}» créée.")
        return redirect('boutique:taches')
    utilisateurs = User.objects.order_by('first_name', 'username')
    return render(request, 'boutique/tache_form.html',
                  {'page': 'taches', 'utilisateurs': utilisateurs,
                   'today': date.today().isoformat()})


@login_required
def tache_statut(request, pk):
    tache = get_object_or_404(Tache, pk=pk)
    if request.method == 'POST':
        nouveau_statut = request.POST.get('statut')
        if nouveau_statut in dict(Tache.STATUT_CHOICES):
            tache.statut = nouveau_statut
            tache.save()
    return redirect('boutique:taches')


@login_required
def tache_supprimer(request, pk):
    tache = get_object_or_404(Tache, pk=pk)
    if request.method == 'POST':
        tache.delete()
        django_messages.success(request, "Tâche supprimée.")
    return redirect('boutique:taches')


# ─── PARAMÈTRES ───────────────────────────────────────────────────────────────

@login_required
@admin_only
def parametres_view(request):
    params = Parametres.get()
    if request.method == 'POST':
        params.nom_boutique     = request.POST.get('nom_boutique', 'Fall Textile')
        params.slogan           = request.POST.get('slogan', '')
        params.adresse          = request.POST.get('adresse', '')
        params.telephone        = request.POST.get('telephone', '')
        params.email            = request.POST.get('email', '')
        params.devise           = request.POST.get('devise', 'FCFA')
        params.tva_taux         = Decimal(request.POST.get('tva_taux', '0'))
        params.theme_couleur    = request.POST.get('theme_couleur', 'gold')
        params.format_date      = request.POST.get('format_date', 'd/m/Y')
        params.langue           = request.POST.get('langue', 'fr')
        params.smtp_host        = request.POST.get('smtp_host', '')
        params.smtp_port        = int(request.POST.get('smtp_port', 587))
        params.smtp_user        = request.POST.get('smtp_user', '')
        params.smtp_password    = request.POST.get('smtp_password', '')
        params.smtp_use_tls     = request.POST.get('smtp_use_tls') == 'on'
        if request.FILES.get('logo'):
            params.logo = request.FILES['logo']
        params.save()
        # Appliquer config email à Django
        from django.conf import settings as dj_settings
        dj_settings.EMAIL_HOST          = params.smtp_host
        dj_settings.EMAIL_PORT          = params.smtp_port
        dj_settings.EMAIL_HOST_USER     = params.smtp_user
        dj_settings.EMAIL_HOST_PASSWORD = params.smtp_password
        dj_settings.EMAIL_USE_TLS       = params.smtp_use_tls
        django_messages.success(request, "Paramètres sauvegardés.")
        return redirect('boutique:parametres')
    return render(request, 'boutique/parametres.html', {'page': 'parametres', 'params': params})


# ─── EXPORTS EXCEL PROFESSIONNELS ─────────────────────────────────────────────

def _workbook_response(filename):
    import xlsxwriter, io
    buf = io.BytesIO()
    wb  = xlsxwriter.Workbook(buf, {'in_memory': True})
    return wb, buf, filename


def _add_header_formats(wb):
    params = Parametres.get()
    return {
        'title':   wb.add_format({'bold': True, 'font_size': 14, 'font_color': '#1A1612',
                                   'bottom': 2, 'bottom_color': '#C8A96E'}),
        'header':  wb.add_format({'bold': True, 'bg_color': '#1A1612', 'font_color': '#FFFFFF',
                                   'border': 1, 'border_color': '#C8A96E', 'align': 'center',
                                   'valign': 'vcenter', 'text_wrap': True}),
        'row_odd': wb.add_format({'bg_color': '#F7F3EC', 'border': 1,
                                   'border_color': '#E8D5A3', 'valign': 'vcenter'}),
        'row_even':wb.add_format({'bg_color': '#FFFFFF', 'border': 1,
                                   'border_color': '#E8D5A3', 'valign': 'vcenter'}),
        'money':   wb.add_format({'num_format': '#,##0', 'bg_color': '#F7F3EC',
                                   'border': 1, 'border_color': '#E8D5A3'}),
        'money_e': wb.add_format({'num_format': '#,##0', 'bg_color': '#FFFFFF',
                                   'border': 1, 'border_color': '#E8D5A3'}),
        'total':   wb.add_format({'bold': True, 'bg_color': '#C8A96E', 'font_color': '#1A1612',
                                   'num_format': '#,##0', 'border': 1, 'border_color': '#8B6914'}),
        'pct':     wb.add_format({'num_format': '0.0"%"', 'bg_color': '#F7F3EC',
                                   'border': 1, 'border_color': '#E8D5A3'}),
        'green':   wb.add_format({'bold': True, 'font_color': '#1D7A5F', 'bg_color': '#E0F2EC',
                                   'border': 1, 'border_color': '#B8EDD8', 'num_format': '#,##0'}),
        'red':     wb.add_format({'bold': True, 'font_color': '#B02020', 'bg_color': '#FCEAEA',
                                   'border': 1, 'border_color': '#F7C1C1', 'num_format': '#,##0'}),
        'devise':  params.devise,
    }


@login_required
@dg_or_admin
def export_stocks_excel(request):
    try:
        wb, buf, _ = _workbook_response('stocks')
        fmt = _add_header_formats(wb)
        ws  = wb.add_worksheet('Stocks')
        ws.set_zoom(85)

        # Titre
        ws.merge_range('A1:J1', f'RAPPORT STOCKS — {Parametres.get().nom_boutique}', fmt['title'])
        ws.set_row(0, 28)
        ws.write('A2', f'Généré le {date.today().strftime("%d/%m/%Y")}',
                 wb.add_format({'italic': True, 'font_color': '#6B5E4A', 'font_size': 9}))

        headers = ['Réf.', 'Nom', 'Genre', 'Matière', 'Couleur', 'Laize(m)',
                   f'Prix achat({fmt["devise"]})', f'Prix vente({fmt["devise"]})',
                   f'Bénéfice/m({fmt["devise"]})', 'Marge%',
                   'Stock(m)', f'Val.achat({fmt["devise"]})',
                   f'Val.vente({fmt["devise"]})', f'Bén.pot.({fmt["devise"]})', 'Statut']
        col_w = [8, 22, 8, 12, 12, 7, 12, 12, 12, 8, 8, 14, 14, 14, 10]
        for i, (h, w) in enumerate(zip(headers, col_w)):
            ws.write(3, i, h, fmt['header'])
            ws.set_column(i, i, w)
        ws.set_row(3, 30)

        produits = Produit.objects.filter(actif=True).order_by('nom')
        totals = {'va': 0, 'vv': 0, 'bp': 0}
        for row, p in enumerate(produits, start=4):
            f  = fmt['row_odd'] if row % 2 == 0 else fmt['row_even']
            fm = fmt['money']   if row % 2 == 0 else fmt['money_e']
            fp = fmt['pct']
            ws.write(row, 0, p.reference, f)
            ws.write(row, 1, p.nom, f)
            ws.write(row, 2, p.get_genre_display(), f)
            ws.write(row, 3, p.get_matiere_display(), f)
            ws.write(row, 4, p.couleur or '—', f)
            ws.write(row, 5, float(p.laize), f)
            ws.write(row, 6, int(p.prix_achat), fm)
            ws.write(row, 7, int(p.prix_vente), fm)
            ws.write(row, 8, int(p.benefice_metre), fmt['green'] if p.benefice_metre >= 0 else fmt['red'])
            ws.write(row, 9, float(p.marge_pct), fp)
            ws.write(row, 10, float(p.stock_metres), f)
            ws.write(row, 11, int(p.valeur_stock_achat), fm)
            ws.write(row, 12, int(p.valeur_stock_vente), fm)
            ws.write(row, 13, int(p.benefice_stock_potentiel),
                     fmt['green'] if p.benefice_stock_potentiel >= 0 else fmt['red'])
            ws.write(row, 14, '⚠ Faible' if p.stock_critique else 'Normal',
                     wb.add_format({'font_color': '#B02020' if p.stock_critique else '#1D7A5F',
                                    'bold': p.stock_critique, 'border': 1, 'border_color': '#E8D5A3'}))
            totals['va'] += int(p.valeur_stock_achat)
            totals['vv'] += int(p.valeur_stock_vente)
            totals['bp'] += int(p.benefice_stock_potentiel)

        # Ligne totaux
        tr = len(list(produits)) + 4
        ws.write(tr, 0, 'TOTAUX', fmt['total'])
        ws.write(tr, 11, totals['va'], fmt['total'])
        ws.write(tr, 12, totals['vv'], fmt['total'])
        ws.write(tr, 13, totals['bp'], fmt['total'])

        ws.freeze_panes(4, 0)
        wb.close()
        buf.seek(0)
        resp = HttpResponse(buf,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        resp['Content-Disposition'] = f'attachment; filename="stocks_{date.today()}.xlsx"'
        return resp
    except ImportError:
        django_messages.error(request, "xlsxwriter non installé : pip install xlsxwriter")
        return redirect('boutique:produits')


@login_required
@dg_or_admin
def export_ventes_excel(request):
    try:
        wb, buf, _ = _workbook_response('ventes')
        fmt = _add_header_formats(wb)
        ws  = wb.add_worksheet('Ventes')

        ws.merge_range('A1:H1', f'RAPPORT VENTES — {Parametres.get().nom_boutique}', fmt['title'])
        ws.set_row(0, 28)

        headers = ['N°', 'Date', 'Client', 'Articles', 'Remise%',
                   f'Sous-total({fmt["devise"]})', f'Total({fmt["devise"]})',
                   f'Bénéfice({fmt["devise"]})', 'Marge%', 'Paiement', 'Statut', 'Vendeur']
        widths  = [14, 14, 20, 7, 7, 14, 14, 14, 8, 12, 10, 16]
        for i, (h, w) in enumerate(zip(headers, widths)):
            ws.write(3, i, h, fmt['header'])
            ws.set_column(i, i, w)
        ws.set_row(3, 28)

        ventes = list(Vente.objects.prefetch_related('lignes').order_by('-date'))
        totals = {'st': 0, 'tot': 0, 'ben': 0}
        for row, v in enumerate(ventes, start=4):
            f  = fmt['row_odd'] if row % 2 == 0 else fmt['row_even']
            fm = fmt['money']   if row % 2 == 0 else fmt['money_e']
            ws.write(row, 0, v.numero, f)
            ws.write(row, 1, v.date.strftime('%d/%m/%Y %H:%M'), f)
            ws.write(row, 2, v.nom_client_affiche, f)
            ws.write(row, 3, v.lignes.count(), f)
            ws.write(row, 4, float(v.remise), f)
            ws.write(row, 5, int(v.sous_total), fm)
            ws.write(row, 6, int(v.montant_total), fm)
            ws.write(row, 7, int(v.benefice_total),
                     fmt['green'] if v.benefice_total >= 0 else fmt['red'])
            marge = round((v.benefice_total / v.cout_total * 100), 1) if v.cout_total > 0 else 0
            ws.write(row, 8, float(marge), fmt['pct'])
            ws.write(row, 9, v.get_mode_paiement_display(), f)
            ws.write(row, 10, v.get_statut_display(), f)
            ws.write(row, 11, v.vendu_par.get_full_name() if v.vendu_par else '—', f)
            totals['st'] += int(v.sous_total)
            totals['tot'] += int(v.montant_total)
            totals['ben'] += int(v.benefice_total)

        tr = len(ventes) + 4
        ws.write(tr, 0, 'TOTAUX', fmt['total'])
        ws.write(tr, 5, totals['st'],  fmt['total'])
        ws.write(tr, 6, totals['tot'], fmt['total'])
        ws.write(tr, 7, totals['ben'], fmt['total'])

        ws.freeze_panes(4, 0)
        wb.close()
        buf.seek(0)
        resp = HttpResponse(buf,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        resp['Content-Disposition'] = f'attachment; filename="ventes_{date.today()}.xlsx"'
        return resp
    except ImportError:
        django_messages.error(request, "xlsxwriter non installé.")
        return redirect('boutique:ventes')


@login_required
@dg_or_admin
def export_achats_excel(request):
    try:
        wb, buf, _ = _workbook_response('achats')
        fmt = _add_header_formats(wb)
        ws  = wb.add_worksheet('Achats')

        ws.merge_range('A1:F1', f'RAPPORT ACHATS — {Parametres.get().nom_boutique}', fmt['title'])
        ws.set_row(0, 28)
        headers = ['N°', 'Date', 'Fournisseur', 'Articles',
                   f'Montant({fmt["devise"]})', 'Notes', 'Créé par']
        widths  = [14, 12, 22, 7, 16, 30, 16]
        for i, (h, w) in enumerate(zip(headers, widths)):
            ws.write(3, i, h, fmt['header'])
            ws.set_column(i, i, w)
        ws.set_row(3, 28)

        achats = list(Achat.objects.prefetch_related('lignes').select_related('fournisseur').order_by('-date'))
        total = 0
        for row, a in enumerate(achats, start=4):
            f  = fmt['row_odd'] if row % 2 == 0 else fmt['row_even']
            fm = fmt['money']   if row % 2 == 0 else fmt['money_e']
            ws.write(row, 0, a.numero, f)
            ws.write(row, 1, a.date.strftime('%d/%m/%Y'), f)
            ws.write(row, 2, a.fournisseur.nom if a.fournisseur else '—', f)
            ws.write(row, 3, a.lignes.count(), f)
            ws.write(row, 4, int(a.montant_total), fm)
            ws.write(row, 5, a.notes or '—', f)
            ws.write(row, 6, a.created_by.get_full_name() if a.created_by else '—', f)
            total += int(a.montant_total)

        tr = len(achats) + 4
        ws.write(tr, 0, 'TOTAL', fmt['total'])
        ws.write(tr, 4, total, fmt['total'])

        ws.freeze_panes(4, 0)
        wb.close()
        buf.seek(0)
        resp = HttpResponse(buf,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        resp['Content-Disposition'] = f'attachment; filename="achats_{date.today()}.xlsx"'
        return resp
    except ImportError:
        django_messages.error(request, "xlsxwriter non installé.")
        return redirect('boutique:achats')


@login_required
@dg_or_admin
def export_benefices_excel(request):
    """Rapport bénéfices avec onglets multiples"""
    try:
        wb, buf, _ = _workbook_response('benefices')
        fmt = _add_header_formats(wb)
        params = Parametres.get()

        # ── Onglet 1 : Résumé global ──
        ws1 = wb.add_worksheet('Résumé')
        ws1.merge_range('A1:E1', f'RAPPORT BÉNÉFICES — {params.nom_boutique}', fmt['title'])
        ws1.set_row(0, 32)
        today_d = date.today()
        debut_mois = today_d.replace(day=1)

        ventes_mois = list(Vente.objects.filter(date__date__gte=debut_mois).prefetch_related('lignes'))
        ca   = sum(v.montant_total for v in ventes_mois)
        cout = sum(v.cout_total    for v in ventes_mois)
        ben  = sum(v.benefice_total for v in ventes_mois)

        resume_data = [
            ['Période', f"{debut_mois.strftime('%d/%m/%Y')} — {today_d.strftime('%d/%m/%Y')}"],
            ['Nb ventes', len(ventes_mois)],
            [f'Chiffre d\'affaires ({params.devise})', int(ca)],
            [f'Coût des marchandises ({params.devise})', int(cout)],
            [f'Bénéfice brut ({params.devise})', int(ben)],
            ['Marge brute (%)', f"{round(ben/ca*100,1) if ca > 0 else 0}%"],
        ]
        ws1.set_column(0, 0, 30)
        ws1.set_column(1, 1, 20)
        for row, (label, val) in enumerate(resume_data, start=3):
            ws1.write(row, 0, label,
                      wb.add_format({'bold': True, 'font_color': '#6B5E4A', 'border': 1,
                                     'border_color': '#E8D5A3', 'bg_color': '#F7F3EC'}))
            ws1.write(row, 1, val,
                      wb.add_format({'bold': True, 'font_color': '#1A1612', 'border': 1,
                                     'border_color': '#E8D5A3'}))

        # ── Onglet 2 : Bénéfice par produit ──
        ws2 = wb.add_worksheet('Par produit')
        ws2.merge_range('A1:G1', 'BÉNÉFICE PAR PRODUIT', fmt['title'])
        ws2.set_row(0, 28)
        h2 = ['Produit', f'Px achat({params.devise})', f'Px vente({params.devise})',
              f'Bén/m({params.devise})', 'Marge%', 'Mètres vendus', f'Bén.total({params.devise})']
        w2 = [22, 14, 14, 14, 8, 12, 16]
        for i, (h, w) in enumerate(zip(h2, w2)):
            ws2.write(3, i, h, fmt['header'])
            ws2.set_column(i, i, w)
        ws2.set_row(3, 28)

        produits = Produit.objects.filter(actif=True).order_by('nom')
        for row, p in enumerate(produits, start=4):
            f  = fmt['row_odd'] if row % 2 == 0 else fmt['row_even']
            fm = fmt['money']   if row % 2 == 0 else fmt['money_e']
            m_vendus = LigneVente.objects.filter(produit=p).aggregate(t=Sum('metres'))['t'] or 0
            ben_t    = float(m_vendus) * int(p.benefice_metre)
            ws2.write(row, 0, p.nom, f)
            ws2.write(row, 1, int(p.prix_achat), fm)
            ws2.write(row, 2, int(p.prix_vente), fm)
            ws2.write(row, 3, int(p.benefice_metre), fmt['green'] if p.benefice_metre >= 0 else fmt['red'])
            ws2.write(row, 4, float(p.marge_pct), fmt['pct'])
            ws2.write(row, 5, float(m_vendus), f)
            ws2.write(row, 6, int(ben_t), fmt['green'] if ben_t >= 0 else fmt['red'])

        # ── Onglet 3 : Bénéfice par vendeur ──
        ws3 = wb.add_worksheet('Par vendeur')
        ws3.merge_range('A1:E1', 'BÉNÉFICE PAR VENDEUR', fmt['title'])
        ws3.set_row(0, 28)
        h3 = ['Vendeur', 'Nb ventes', f'CA({params.devise})',
              f'Bénéfice({params.devise})', 'Marge%']
        for i, h in enumerate(h3):
            ws3.write(3, i, h, fmt['header'])
            ws3.set_column(i, i, 18)
        ws3.set_row(3, 28)

        vendeurs = User.objects.filter(vente__isnull=False).distinct()
        for row, u in enumerate(vendeurs, start=4):
            ventes_u = list(Vente.objects.filter(vendu_par=u).prefetch_related('lignes'))
            ca_u = sum(v.montant_total for v in ventes_u)
            ben_u = sum(v.benefice_total for v in ventes_u)
            marge_u = round(ben_u / ca_u * 100, 1) if ca_u > 0 else 0
            f  = fmt['row_odd'] if row % 2 == 0 else fmt['row_even']
            fm = fmt['money']   if row % 2 == 0 else fmt['money_e']
            ws3.write(row, 0, u.get_full_name() or u.username, f)
            ws3.write(row, 1, len(ventes_u), f)
            ws3.write(row, 2, int(ca_u),  fm)
            ws3.write(row, 3, int(ben_u), fmt['green'] if ben_u >= 0 else fmt['red'])
            ws3.write(row, 4, float(marge_u), fmt['pct'])

        for ws in [ws1, ws2, ws3]:
            ws.freeze_panes(4, 0)
        wb.close()
        buf.seek(0)
        resp = HttpResponse(buf,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        resp['Content-Disposition'] = f'attachment; filename="benefices_{date.today()}.xlsx"'
        return resp
    except ImportError:
        django_messages.error(request, "xlsxwriter non installé.")
        return redirect('boutique:dashboard')


# ─── API JSON ─────────────────────────────────────────────────────────────────

@login_required
def api_stats_dashboard(request):
    today = date.today()
    mois_data = []
    for i in range(11, -1, -1):
        debut = (today.replace(day=1) - timedelta(days=i * 30)).replace(day=1)
        import calendar
        dernier = calendar.monthrange(debut.year, debut.month)[1]
        fin = debut.replace(day=dernier)
        ventes = list(Vente.objects.filter(date__date__gte=debut,
                                            date__date__lte=fin).prefetch_related('lignes'))
        ca  = sum(v.montant_total for v in ventes)
        ben = sum(v.benefice_total for v in ventes)
        mois_data.append({'mois': debut.strftime('%b %y'), 'ca': int(ca), 'benefice': int(ben),
                           'nb': len(ventes)})

    genre_data = {}
    for lv in LigneVente.objects.select_related('produit').filter(
            vente__date__date__gte=today.replace(day=1)):
        g = lv.produit.get_genre_display()
        genre_data[g] = genre_data.get(g, 0) + float(lv.metres)

    top = []
    for p in Produit.objects.filter(actif=True):
        m = LigneVente.objects.filter(produit=p).aggregate(t=Sum('metres'))['t'] or 0
        if m > 0:
            top.append({'nom': p.nom, 'metres': float(m), 'benefice': float(m) * int(p.benefice_metre)})
    top.sort(key=lambda x: x['metres'], reverse=True)

    return JsonResponse({'mois_data': mois_data, 'genre_data': genre_data, 'top_produits': top[:5]})


@login_required
def api_stats_ventes(request):
    import calendar
    periode = request.GET.get('periode', 'mois')
    today   = date.today()
    if periode == 'semaine':
        debut  = today - timedelta(days=today.weekday())
        labels = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim']
        data   = [int(sum(v.montant_total for v in Vente.objects.filter(
                    date__date=debut + timedelta(days=i)).prefetch_related('lignes')))
                  for i in range(7)]
    else:
        debut  = today.replace(day=1)
        nb     = calendar.monthrange(today.year, today.month)[1]
        labels = [str(i) for i in range(1, nb + 1)]
        data   = [int(sum(v.montant_total for v in Vente.objects.filter(
                    date__date=today.replace(day=i)).prefetch_related('lignes')))
                  for i in range(1, nb + 1)]
    return JsonResponse({'labels': labels, 'data': data})


@login_required
def api_produits_search(request):
    q  = request.GET.get('q', '')
    qs = Produit.objects.filter(actif=True, stock_metres__gt=0)
    if q:
        qs = qs.filter(Q(nom__icontains=q) | Q(reference__icontains=q))
    return JsonResponse({'produits': [
        {'id': p.pk, 'nom': p.nom, 'reference': p.reference,
         'prix_vente': int(p.prix_vente), 'prix_achat': int(p.prix_achat),
         'benefice_metre': int(p.benefice_metre),
         'stock': float(p.stock_metres), 'genre': p.get_genre_display()}
        for p in qs[:10]]})
