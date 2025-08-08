from django.shortcuts import render, redirect, get_object_or_404
from .models import MosqueCommittee, Donor, RamadhanCommittee, QurbanCommittee, RamadhanDonation, QurbanDonation, DeliveryWorker, DeliveryTask, Recipient,DonationRecipientMatch
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from datetime import datetime
from django.utils.dateparse import parse_date
from django.db.models import Count, Sum, Q
from django.shortcuts import render
from collections import defaultdict
from django.http import HttpResponseRedirect
import math
from django.template.loader import get_template
from xhtml2pdf import pisa
from django.templatetags.static import static
from django.db.models.functions import TruncMonth





# Create your views here.

#generate pdf infa receipt
def render_to_pdf(template_src, context_dict={}):
    template = get_template(template_src)
    html = template.render(context_dict)
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="donor_receipt.pdf"'
    pisa_status = pisa.CreatePDF(html, dest=response)
    if pisa_status.err:
        return HttpResponse('We had some errors <pre>' + html + '</pre>')
    return response

def download_receipt_pdf(request, donation_id):
    donation = RamadhanDonation.objects.get(id=donation_id)
    context = {
        'donation': donation,
        'paid_stamp_url': request.build_absolute_uri(static('paid_stamp.jpg'))
    }
    return render_to_pdf('infareceipt.html', context)

def infareceipt(request, donation_id):
    donation = RamadhanDonation.objects.get(id=donation_id)
    context = {'donation': donation}
    return render(request, 'infareceipt.html', context)

#generate receipt for qurban
def download_receipt_pdf_qurban(request, qurban_id):
    qurban = QurbanDonation.objects.get(id=qurban_id)
    context = {
        'qurban': qurban,
        'paid_stamp_url': request.build_absolute_uri(static('paid_stamp.jpg'))
    }
    return render_to_pdf('qurbanreceipt.html', context)

def qurbanreceipt(request, qurban_id):
    qurban = QurbanDonation.objects.get(id=qurban_id)
    context = {'qurban': qurban}
    return render(request, 'qurbanreceipt.html', context)

#print report utk admin 
def qurbanreportprint(request):

    month = request.GET.get('month')
    year = request.GET.get('year')

    donations = QurbanDonation.objects.all()
    if month and year:
        try:
            month = int(month)
            year = int(year)
            donations = donations.filter(pickup_date__month=month, pickup_date__year=year)
        except ValueError:
            pass 


    whole_by_animal = defaultdict(int)
    part_amount_by_animal = defaultdict(int)

    for d in donations:
        animal = d.animal_type.strip() if d.animal_type else 'Unknown'
        if d.participation_type == 'whole':
            whole_by_animal[animal] += 1
        elif d.participation_type == 'part':
            part_amount_by_animal[animal] += d.part_amount or 0

    animal_types = set(whole_by_animal.keys()) | set(part_amount_by_animal.keys())
    animal_stats = []
    for animal in sorted(animal_types):
        whole = whole_by_animal.get(animal, 0)
        part = part_amount_by_animal.get(animal, 0)
        part_to_whole = part // 7
        part_remainder = part % 7

        if part_to_whole == 0:
            whole_equivalent = f"{part_remainder}/7" if part_remainder else "0"
        else:
            whole_equivalent = f"{part_to_whole}" if part_remainder == 0 else f"{part_to_whole} {part_remainder}/7"

        total_combined = whole + (part / 7)

        animal_stats.append({
            'animal': animal,
            'whole': whole,
            'part': part,
            'whole_equivalent_from_part': whole_equivalent,
            'total_combined_equivalent': round(total_combined, 2),
        })

    context = {

        "selected_month": month,
        "selected_year": year,
        "month_list": list(range(1, 13)),
        "year_list": [2023, 2024, 2025],
        "total_donations": donations.count(),
        "total_participants": donations.count(),

        "count_whole": donations.filter(participation_type='whole').count(),
        "count_part": donations.filter(participation_type='part').count(),
        "count_none": donations.filter(participation_type__isnull=True).count(),

        "animals_count": donations.values('animal_type').annotate(count=Count('id')),
        "animals_amount": donations.values('animal_type').annotate(
            total_whole=Sum('whole_amount'),
            total_part=Sum('part_amount')
        ),

        "donate_meat_stats": donations.values('donate_meat').annotate(count=Count('id')),
        "collection_method": donations.values('collection_meat_type').annotate(count=Count('id')),
        "pickup_schedule": donations.values('pickup_date', 'pickup_time').annotate(count=Count('id')),
        "location_stats": donations.values('location').annotate(count=Count('id')),
        "recipient_stats": donations.values('recipient_type').annotate(count=Count('id')),
        "payment_proof_stats": {
            "submitted": donations.exclude(payment_proof='').exclude(payment_proof__isnull=True).count(),
            "not_submitted": donations.filter(Q(payment_proof='') | Q(payment_proof__isnull=True)).count(),
        },

        "donor_contributions": donations.values('donor__name').annotate(
            total=Count('id'),
            whole=Sum('whole_amount'),
            part=Sum('part_amount')
        ),

        "animal_stats": animal_stats,
    }

    return render(request, 'qurbanreportprint.html', context)

#print report utk admin
def infareportprint(request):
    month = request.GET.get('month')
    year = request.GET.get('year')

    donations = RamadhanDonation.objects.all()

    if month and year:
        try:
            month = int(month)
            year = int(year)
            donations = donations.filter(
                Q(sponsor_meal_date__month=month, sponsor_meal_date__year=year) |
                Q(akad_datetime__month=month, akad_datetime__year=year)
            )
        except ValueError:
            pass 

    # General counts
    total_donations = donations.count()
    total_zakat = donations.filter(donation_type='zakat').count()
    total_general = donations.filter(donation_type='general').count()
    total_iftar = donations.filter(donation_type='iftar').count()

    # Zakat summary
    zakat_donations = donations.filter(donation_type='zakat')
    zakat_sum = zakat_donations.aggregate(total_zakat=Sum('zakat_amount'))['total_zakat'] or 0
    zakat_people = zakat_donations.aggregate(total_people=Sum('number_of_people'))['total_people'] or 0
    zakat_akad_types = zakat_donations.values('akad_type').annotate(count=Count('id'))

    # Zakat breakdown by amount category (7, 15, 22)
    zakat_breakdown = zakat_donations.values('zakat_amount').annotate(
        total_people=Sum('number_of_people'),
        donation_count=Count('id')
    ).filter(zakat_amount__in=[7, 15, 22]).order_by('zakat_amount')

    # Calculate total RM7, RM15, RM22 zakat amounts based on people count * amount
    rm7_total = 0
    rm15_total = 0
    rm22_total = 0
    for item in zakat_breakdown:
        if item['zakat_amount'] == 7:
            rm7_total = 7 * (item['total_people'] or 0)
        elif item['zakat_amount'] == 15:
            rm15_total = 15 * (item['total_people'] or 0)
        elif item['zakat_amount'] == 22:
            rm22_total = 22 * (item['total_people'] or 0)

    # General summary
    general_donations = donations.filter(donation_type='general')
    general_sum = general_donations.aggregate(total_general=Sum('general_amount'))['total_general'] or 0
    general_recipient_types = general_donations.values('recipient_type').annotate(count=Count('id'))

    # Iftar summary
    iftar_donations = donations.filter(donation_type='iftar')
    iftar_type_counts = iftar_donations.values('iftar_type').annotate(count=Count('id'))
    total_money_donations = iftar_donations.aggregate(total_money=Sum('money_amount'))['total_money'] or 0

    food_donations = iftar_donations.filter(iftar_type__iexact='food')
    meal_breakdown = food_donations.values('meal_name').annotate(count=Count('id'))
    location_counts = food_donations.values('location').annotate(count=Count('id'))
    delivery_methods = food_donations.values('delivery_type').annotate(count=Count('id'))

    context = {
        "selected_month": month,
        "selected_year": year,
        "month_list": list(range(1, 13)),
        "year_list": [2023, 2024, 2025],
        "total_donations": donations.count(),
        "total_donations": total_donations,

        # Counts by donation type
        "total_zakat": total_zakat,
        "total_general": total_general,
        "total_iftar": total_iftar,

        # Zakat details
        "zakat_sum": zakat_sum,
        "zakat_people": zakat_people,
        "zakat_akad_types": zakat_akad_types,
        "zakat_breakdown": zakat_breakdown,

        # Zakat totals by amount category
        "rm7_total": rm7_total,
        "rm15_total": rm15_total,
        "rm22_total": rm22_total,

        # General details
        "general_sum": general_sum,
        "general_recipient_types": general_recipient_types,

        # Iftar details
        "iftar_type_counts": iftar_type_counts,
        "total_money_donations": total_money_donations,
        "meal_breakdown": meal_breakdown,
        "location_counts": location_counts,
        "delivery_methods": delivery_methods,
    }

    return render(request, 'infareportprint.html', context)

#print report utk ajk infa
def printinfareport(request):
    month = request.GET.get('month')
    year = request.GET.get('year')

    donations = RamadhanDonation.objects.all()

    if month and year:
        try:
            month = int(month)
            year = int(year)
            donations = donations.filter(
                Q(sponsor_meal_date__month=month, sponsor_meal_date__year=year) |
                Q(akad_datetime__month=month, akad_datetime__year=year)
            )
        except ValueError:
            pass 

    # General counts
    total_donations = donations.count()
    total_zakat = donations.filter(donation_type='zakat').count()
    total_general = donations.filter(donation_type='general').count()
    total_iftar = donations.filter(donation_type='iftar').count()

    # Zakat summary
    zakat_donations = donations.filter(donation_type='zakat')
    zakat_sum = zakat_donations.aggregate(total_zakat=Sum('zakat_amount'))['total_zakat'] or 0
    zakat_people = zakat_donations.aggregate(total_people=Sum('number_of_people'))['total_people'] or 0
    zakat_akad_types = zakat_donations.values('akad_type').annotate(count=Count('id'))

    # Zakat breakdown by amount category (7, 15, 22)
    zakat_breakdown = zakat_donations.values('zakat_amount').annotate(
        total_people=Sum('number_of_people'),
        donation_count=Count('id')
    ).filter(zakat_amount__in=[7, 15, 22]).order_by('zakat_amount')

    # Calculate total RM7, RM15, RM22 zakat amounts based on people count * amount
    rm7_total = 0
    rm15_total = 0
    rm22_total = 0
    for item in zakat_breakdown:
        if item['zakat_amount'] == 7:
            rm7_total = 7 * (item['total_people'] or 0)
        elif item['zakat_amount'] == 15:
            rm15_total = 15 * (item['total_people'] or 0)
        elif item['zakat_amount'] == 22:
            rm22_total = 22 * (item['total_people'] or 0)

    # General summary
    general_donations = donations.filter(donation_type='general')
    general_sum = general_donations.aggregate(total_general=Sum('general_amount'))['total_general'] or 0
    general_recipient_types = general_donations.values('recipient_type').annotate(count=Count('id'))

    # Iftar summary
    iftar_donations = donations.filter(donation_type='iftar')
    iftar_type_counts = iftar_donations.values('iftar_type').annotate(count=Count('id'))
    total_money_donations = iftar_donations.aggregate(total_money=Sum('money_amount'))['total_money'] or 0

    food_donations = iftar_donations.filter(iftar_type__iexact='food')
    meal_breakdown = food_donations.values('meal_name').annotate(count=Count('id'))
    location_counts = food_donations.values('location').annotate(count=Count('id'))
    delivery_methods = food_donations.values('delivery_type').annotate(count=Count('id'))

    context = {
        "selected_month": month,
        "selected_year": year,
        "month_list": list(range(1, 13)),
        "year_list": [2023, 2024, 2025],
        "total_donations": donations.count(),
        "total_donations": total_donations,

        # Counts by donation type
        "total_zakat": total_zakat,
        "total_general": total_general,
        "total_iftar": total_iftar,

        # Zakat details
        "zakat_sum": zakat_sum,
        "zakat_people": zakat_people,
        "zakat_akad_types": zakat_akad_types,
        "zakat_breakdown": zakat_breakdown,

        # Zakat totals by amount category
        "rm7_total": rm7_total,
        "rm15_total": rm15_total,
        "rm22_total": rm22_total,

        # General details
        "general_sum": general_sum,
        "general_recipient_types": general_recipient_types,

        # Iftar details
        "iftar_type_counts": iftar_type_counts,
        "total_money_donations": total_money_donations,
        "meal_breakdown": meal_breakdown,
        "location_counts": location_counts,
        "delivery_methods": delivery_methods,
    }

    return render(request, 'printinfareport.html', context)

#print report utk ajk qurban
def printqurbanreport(request):

    month = request.GET.get('month')
    year = request.GET.get('year')

    donations = QurbanDonation.objects.all()
    if month and year:
        try:
            month = int(month)
            year = int(year)
            donations = donations.filter(pickup_date__month=month, pickup_date__year=year)
        except ValueError:
            pass 


    whole_by_animal = defaultdict(int)
    part_amount_by_animal = defaultdict(int)

    for d in donations:
        animal = d.animal_type.strip() if d.animal_type else 'Unknown'
        if d.participation_type == 'whole':
            whole_by_animal[animal] += 1
        elif d.participation_type == 'part':
            part_amount_by_animal[animal] += d.part_amount or 0

    animal_types = set(whole_by_animal.keys()) | set(part_amount_by_animal.keys())
    animal_stats = []
    for animal in sorted(animal_types):
        whole = whole_by_animal.get(animal, 0)
        part = part_amount_by_animal.get(animal, 0)
        part_to_whole = part // 7
        part_remainder = part % 7

        if part_to_whole == 0:
            whole_equivalent = f"{part_remainder}/7" if part_remainder else "0"
        else:
            whole_equivalent = f"{part_to_whole}" if part_remainder == 0 else f"{part_to_whole} {part_remainder}/7"

        total_combined = whole + (part / 7)

        animal_stats.append({
            'animal': animal,
            'whole': whole,
            'part': part,
            'whole_equivalent_from_part': whole_equivalent,
            'total_combined_equivalent': round(total_combined, 2),
        })

    context = {

        "selected_month": month,
        "selected_year": year,
        "month_list": list(range(1, 13)),
        "year_list": [2023, 2024, 2025],
        "total_donations": donations.count(),
        "total_participants": donations.count(),

        "count_whole": donations.filter(participation_type='whole').count(),
        "count_part": donations.filter(participation_type='part').count(),
        "count_none": donations.filter(participation_type__isnull=True).count(),

        "animals_count": donations.values('animal_type').annotate(count=Count('id')),
        "animals_amount": donations.values('animal_type').annotate(
            total_whole=Sum('whole_amount'),
            total_part=Sum('part_amount')
        ),

        "donate_meat_stats": donations.values('donate_meat').annotate(count=Count('id')),
        "collection_method": donations.values('collection_meat_type').annotate(count=Count('id')),
        "pickup_schedule": donations.values('pickup_date', 'pickup_time').annotate(count=Count('id')),
        "location_stats": donations.values('location').annotate(count=Count('id')),
        "recipient_stats": donations.values('recipient_type').annotate(count=Count('id')),
        "payment_proof_stats": {
            "submitted": donations.exclude(payment_proof='').exclude(payment_proof__isnull=True).count(),
            "not_submitted": donations.filter(Q(payment_proof='') | Q(payment_proof__isnull=True)).count(),
        },

        "donor_contributions": donations.values('donor__name').annotate(
            total=Count('id'),
            whole=Sum('whole_amount'),
            part=Sum('part_amount')
        ),

        "animal_stats": animal_stats,
    }

    return render(request, 'printqurbanreport.html', context)

#VISITOR MAINPAGE
def mainpage(request):
    return render(request, "mainpage.html")

#logout 
def logoutadmin(request):
    return render(request, "logoutadmin.html")

def logoutinfa(request):
    return render(request, "logoutinfa.html")

def logoutdelivery(request):
    return render(request, "logoutdelivery.html")

def logoutqurban(request):
    return render(request, "logoutqurban.html")

#superadmin MAINPAGE
import json
from django.core.serializers.json import DjangoJSONEncoder

def adminmainpage(request):
    total_donors = Donor.objects.count()
    total_committee = MosqueCommittee.objects.count()
    total_recipients = Recipient.objects.count()
    reviews_pending = DeliveryTask.objects.filter(review_status="Pending").count()

    role_distribution = MosqueCommittee.objects.values('role').annotate(count=Count('role')).order_by('role')
    donation_trend = RamadhanDonation.objects.annotate(month=TruncMonth('akad_datetime')).values('month').annotate(count=Count('id')).order_by('month')
    animal_distribution = QurbanDonation.objects.values('animal_type').annotate(count=Count('animal_type')).order_by('animal_type')

    context = {
        'total_donors': total_donors,
        'total_committee': total_committee,
        'total_recipients': total_recipients,
        'reviews_pending': reviews_pending,
        'role_distribution': role_distribution, 
        'donation_trend': json.dumps(list(donation_trend), cls=DjangoJSONEncoder),
        'animal_distribution': json.dumps(list(animal_distribution), cls=DjangoJSONEncoder),
    }
    return render(request, "adminmainpage.html", context)

#infaajk MAINPAGE
def infamainpage(request):
    total_donors = RamadhanDonation.objects.count()
    total_committee = MosqueCommittee.objects.count()
    total_recipients = Recipient.objects.count()
    assigned_ids = DonationRecipientMatch.objects.filter(
        status='Assigned',
        donation__donation_type='general'
    ).values_list('donation_id', flat=True)

    matching_pending = RamadhanDonation.objects.filter(
        donation_type='general'
    ).exclude(id__in=assigned_ids).count()

    role_distribution = MosqueCommittee.objects.values('role').annotate(count=Count('role')).order_by('role')
    
    context = {
        'total_donors': total_donors,
        'total_committee': total_committee,
        'total_recipients': total_recipients,
        'matching_pending': matching_pending,
        'role_distribution': role_distribution, 
    }
    return render(request, "infaajkmainpage.html", context)

#qurban ajk mainpage
def qurbanmainpage(request):
    total_donors = QurbanDonation.objects.count()
    total_committee = MosqueCommittee.objects.count()
    total_recipients = Recipient.objects.count()
    assigned_ids = DonationRecipientMatch.objects.filter(
        status='Assigned',
        donation__donation_type='general'
    ).values_list('donation_id', flat=True)

    matching_pending = QurbanDonation.objects.filter(
        donate_meat=True
    ).exclude(id__in=assigned_ids).count()

    role_distribution = MosqueCommittee.objects.values('role').annotate(count=Count('role')).order_by('role')
    
    context = {
        'total_donors': total_donors,
        'total_committee': total_committee,
        'total_recipients': total_recipients,
        'matching_pending': matching_pending,
        'role_distribution': role_distribution, 
    }
    return render(request, "qurbanajkmainpage.html", context)

#delivery worker mainpage
def deliverymainpage(request):
    current_task_id = request.session.get('current_task_id')
    task = None

    if current_task_id:
        task = DeliveryTask.objects.filter(taskID=current_task_id).first()

    total_donors = DonationRecipientMatch.objects.count()
    total_committee = MosqueCommittee.objects.count()
    total_recipients = Recipient.objects.count()

    review_pending = DeliveryTask.objects.filter(worker__isnull=True).count()

    role_distribution = MosqueCommittee.objects.values('role').annotate(count=Count('role')).order_by('role')

  
    context = {
        'total_donors': total_donors,
        'total_committee': total_committee,
        'total_recipients': total_recipients,
        'reviews_pending': review_pending,
        'role_distribution': role_distribution,
        'task_id': current_task_id,
        'task': task,
    }

    return render(request, 'deliverymainpage.html', context)


#login
def login(request):
    if request.method == "POST":
        useric = request.POST["useric"]
        password = request.POST["password"]

        user = MosqueCommittee.objects.filter(useric=useric, password=password).first()
        if user:
            request.session['name'] = user.name
            request.session['useric'] = user.useric

            if user.role == "Admin":
                return redirect("/adminmainpage")
            elif user.role == "Ramadhan Committee":
                return redirect("/infaajkmainpage")
            elif user.role == "Qurban Committee":
                return redirect("/qurbanajkmainpage")
            elif user.role == "Delivery Worker":
                request.session['worker_id'] = user.useric  # used later to find DeliveryWorker
                return redirect("/deliverymainpage")

        return render(request, "login.html", {"message": "Invalid credentials"})

    return render(request, "login.html")

#REGISTER INFA
def registerinfa(request):
    return render(request, "registerinfa.html")

def submit_infa(request):
    if request.method == 'POST':
        useric = request.POST.get('userIC')
        phone = request.POST.get('phone')
        email = request.POST.get('email')

        # tgk donor wujud ke tak, kalau tak dia buat
        donor, created = Donor.objects.get_or_create(useric=useric, defaults={'phone': phone, 'email': email})
        if not created:
            # Optionally update phone and email if changed
            donor.phone = phone
            donor.email = email
            donor.save()

        donation_type = request.POST.get('donationType')
        donation = RamadhanDonation(donor=donor, donation_type=donation_type)

        if donation_type == 'zakat':
            donation.akad_type = request.POST.get('akadType')
            akad_date_str = request.POST.get('akadDate')
            if akad_date_str:
                try:
                    akad_datetime = datetime.fromisoformat(akad_date_str)
                    donation.akad_datetime = akad_datetime
                except ValueError:
                    pass

            amount = request.POST.get('amount')
            if amount == '7':
                donation.zakat_amount = 7
            elif amount == '15':
                donation.zakat_amount = 15
            elif amount == '22':
                donation.zakat_amount = 22

            number_of_people = request.POST.get('numberOfPeople')
            if number_of_people and number_of_people.isdigit():
                donation.number_of_people = int(number_of_people)

            if 'zakat_proof' in request.FILES:
                donation.zakat_proof = request.FILES['zakat_proof']


        elif donation_type == 'general':
            donation.recipient_type = request.POST.get('recipientType')
            general_amount = request.POST.get('amountOfMoney')
            if general_amount:
                try:
                    donation.general_amount = float(general_amount)
                except ValueError:
                    pass

            if 'general_proof' in request.FILES:
                donation.general_proof = request.FILES['general_proof']


        elif donation_type == 'iftar':
            donation.iftar_type = request.POST.get('iftar_type')

            date_str = request.POST.get('sponsor_meal_date')
            if date_str:
                d = parse_date(date_str)
                if d:
                    donation.sponsor_meal_date = d

            if donation.iftar_type == 'Food':
                donation.meal_name = request.POST.get('meal_name')
                donation.ingredients = request.POST.get('ingredients')
                donation.meal_type = request.POST.get('meal_type')
                donation.packaging_type = request.POST.get('packaging_type')
                donation.delivery_type = request.POST.get('delivery_type')

                time_str = request.POST.get('delivery_time')
                if time_str:
                    t = datetime.strptime(time_str, "%H:%M").time() #tukar date
                    if t:
                        donation.delivery_time = t

                donation.location = request.POST.get('location')

            elif donation.iftar_type == 'Money':
                money_amount_str = request.POST.get('money_amount')
                try:
                    donation.money_amount = float(money_amount_str)
                except (ValueError, TypeError):
                    pass

                if 'iftar_proof' in request.FILES:
                    donation.iftar_proof = request.FILES['iftar_proof']


        donation.save()

        messages.success(request, "Donation submitted successfully.")
        return render(request, 'infaconfirmation.html', {'donation': donation})

    return render(request, 'registerinfa.html')  

#DISPLAY INFA DONOR LIST
def displayinfa (request):
    userinfo = Donor.objects.all()
    zakatdonation = RamadhanDonation.objects.filter(donation_type='zakat')
    generaldonation = RamadhanDonation.objects.filter(donation_type='general')
    iftarfood = RamadhanDonation.objects.filter(donation_type='iftar', iftar_type='Food')
    iftarmoney = RamadhanDonation.objects.filter(donation_type='iftar', iftar_type='Money')
    dict = {
        #'nama variable dlm html': nama variable dlm views.py
        'userinfo': userinfo,
        'zakat_donations': zakatdonation,
        'general_donations': generaldonation,
        'iftar_food': iftarfood,
        'iftar_money':iftarmoney,
    }

    return render(request, "infadonorlist.html", dict)

#delete infa list kt admin
def confirmdelete(request, id):
    donation = get_object_or_404(RamadhanDonation, id=id)
    return render(request, 'admindeleteinfa.html', {'donation': donation})

def deletedonation(request, id):
    donation = get_object_or_404(RamadhanDonation, id=id)
    donation.delete()
    messages.success(request, "Donation successfully deleted.")
    return redirect('displayinfa')

#display infa ajk
def displayinfaajk (request):
    userinfo = Donor.objects.all()
    zakatdonation = RamadhanDonation.objects.filter(donation_type='zakat')
    generaldonation = RamadhanDonation.objects.filter(donation_type='general')
    iftarfood = RamadhanDonation.objects.filter(donation_type='iftar', iftar_type='Food')
    iftarmoney = RamadhanDonation.objects.filter(donation_type='iftar', iftar_type='Money')
    dict = {
        #'nama variable dlm html': nama variable dlm views.py
        'userinfo': userinfo,
        'zakat_donations': zakatdonation,
        'general_donations': generaldonation,
        'iftar_food': iftarfood,
        'iftar_money':iftarmoney,
    }

    return render(request, "ajkinfalist.html", dict)


#delete infa for ajk
def confirmdeleteinfa(request, id):
    donation = get_object_or_404(RamadhanDonation, id=id)
    return render(request, 'confirmdeleteinfa.html', {'donation': donation})

def deletedonationinfa(request, id):
    donation = get_object_or_404(RamadhanDonation, id=id)
    donation.delete()
    messages.success(request, "Donation successfully deleted.")
    return redirect('displayinfaajk')

#REGISTER QURBAN
def registerqurban(request):
    return render(request, "registerqurban.html")

def submit_qurban(request):
    if request.method == 'POST':
        useric = request.POST.get('userIC')
        name = request.POST.get('name')
        phone = request.POST.get('phone')
        email = request.POST.get('email')

        # Get or create Donor instance
        try:
            donor = Donor.objects.get(useric=useric)
            donor.name = name
            donor.phone = phone
            donor.email = email
            donor.save()
        except Donor.DoesNotExist:
            donor = Donor.objects.create(
                useric=useric,
                name=name,
                phone=phone,
                email=email
            )

        # Qurban donation fields
        animalType = request.POST.get('animalType')
        participationType = request.POST.get('participationType')
        wholeAmount = request.POST.get('wholeAmount', '')
        partAmount = request.POST.get('partAmount', '')
        donateMeat = request.POST.get('donateMeat') == 'on'
        recipientType = request.POST.get('recipientType', '')
        deliveryMethod = request.POST.get('deliveryMethod')
        pickupDateStr = request.POST.get('pickupDate')
        pickupTimeStr = request.POST.get('pickupTime')
        houseAddress = request.POST.get('houseAddress', '')
        payment_proof_file = request.FILES.get('qurban_proof')

        # Parse date and time
        pickupDate = None
        if pickupDateStr:
            try:
                pickupDate = datetime.strptime(pickupDateStr, '%Y-%m-%d').date()
            except ValueError:
                return render(request, 'registerqurban.html', {
                    'error': 'Invalid pickup date format. Use YYYY-MM-DD.'
                })

        pickupTime = None
        if pickupTimeStr:
            try:
                pickupTime = datetime.strptime(pickupTimeStr, '%H:%M').time()
            except ValueError:
                return render(request, 'registerqurban.html', {
                    'error': 'Invalid pickup time format. Use HH:MM.'
                })

        # Price lookup based on animal type and participation
        prices = {
            'goat': {'whole': 900},
            'sheep': {'whole': 900},
            'camel': {'part': 590, 'whole': 4130},
            'cow': {'part': 850, 'whole': 5950},
            'buffalo': {'part': 850, 'whole': 5950},
        }

        price_per_unit = prices.get(animalType, {}).get(participationType)
        total_price = 0

        try:
            if price_per_unit:
                if participationType == 'whole' and wholeAmount:
                    total_price = int(wholeAmount) * price_per_unit
                elif participationType == 'part' and partAmount:
                    total_price = int(partAmount) * price_per_unit
            else:
                return render(request, 'registerqurban.html', {
                    'error': 'Invalid combination of animal type and participation type.'
                })
        except ValueError:
            return render(request, 'registerqurban.html', {
                'error': 'Invalid number format for whole or part amount.'
            })

        # Save QurbanDonation record
        qurban = QurbanDonation.objects.create(
            donor=donor,
            animal_type=animalType,
            participation_type=participationType,
            whole_amount=int(wholeAmount) if wholeAmount else None,
            part_amount=int(partAmount) if partAmount else None,
            donate_meat=donateMeat,
            recipient_type=recipientType,
            collection_meat_type=deliveryMethod,
            pickup_date=pickupDate,
            pickup_time=pickupTime,
            location=houseAddress,
            payment_proof=payment_proof_file,
            total_price=total_price
        )

        return render(request, 'qurbanconfirmation.html', {'qurban': qurban})

    return render(request, 'registerqurban.html')
  
#DISPLAY QURBAN LIST
def displayqurban(request):
    userinfo = Donor.objects.all()
    donate_whole = QurbanDonation.objects.filter(participation_type="whole", donate_meat=True)
    donate_part = QurbanDonation.objects.filter(participation_type="part", donate_meat=True)

    # nak pegang calculated parts
    donate_whole_calculated = []
    donate_part_calculated = []

    # calculation utk whole donation
    for qurban_obj in donate_whole:
        if qurban_obj.whole_amount is not None:
            # 1 whole equals to 7 parts
            # clculation based on 1/3 of equivalent 7 parts for donation
            equivalent_parts = qurban_obj.whole_amount * 7
            donation_portion = (1 / 3) * equivalent_parts
            qurban_obj.amount_to_donate = round(donation_portion, 2)

            # each 1 part = 2 recipients tp nnt round senang nak kira
            qurban_obj.number_recipients = math.ceil(donation_portion * 2)
        else:
            qurban_obj.amount_to_donate = None
            qurban_obj.number_recipients = None
        donate_whole_calculated.append(qurban_obj)

    # calculation part donation
    for qurban_obj in donate_part:
        if qurban_obj.part_amount is not None:
            # 1/3 of each part untuk donation
            donation_portion = (1 / 3) * qurban_obj.part_amount
            qurban_obj.amount_to_donate = round(donation_portion, 2)

            # each 1 part = 5 recipients ni pun round jgk
            qurban_obj.number_recipients = math.ceil(donation_portion * 2)
        else:
            qurban_obj.amount_to_donate = None
            qurban_obj.number_recipients = None
        donate_part_calculated.append(qurban_obj)

    # data user yg tak donate meat
    non_donate_list = QurbanDonation.objects.filter(donate_meat=False)

    context = {
        'userinfo': userinfo,
        'donate_whole': donate_whole_calculated, # pass sekali dgn calculated values
        'donate_part': donate_part_calculated,   # pass sekali dgn calculated values
        'non_donate_list': non_donate_list
    }

    return render(request, "qurbandonorlist.html", context)

#delete qurban list kt page admin
def confirmdeletequrban(request, id):
    qurban = get_object_or_404(QurbanDonation, id=id)
    return render(request, "confirmdeletequrban.html", {'qurban':qurban})

def deletequrban(request, id):
    qurban = get_object_or_404(QurbanDonation, id=id)
    qurban.delete()
    messages.success(request, "Data successfully deleted.")
    return redirect('displayqurban')

#display qurban for ajk
def displayqurbanajk(request):
    userinfo = Donor.objects.all()
    donate_whole = QurbanDonation.objects.filter(participation_type="whole", donate_meat=True)
    donate_part = QurbanDonation.objects.filter(participation_type="part", donate_meat=True)

    # nak pegang calculated parts
    donate_whole_calculated = []
    donate_part_calculated = []

    # calculation utk whole donation
    for qurban_obj in donate_whole:
        if qurban_obj.whole_amount is not None:
            # 1 whole equals to 7 parts
            # clculation based on 1/3 of equivalent 7 parts for donation
            equivalent_parts = qurban_obj.whole_amount * 7
            donation_portion = (1 / 3) * equivalent_parts
            qurban_obj.amount_to_donate = round(donation_portion, 2)

            # each 1 part = 2 recipients tp nnt round senang nak kira
            qurban_obj.number_recipients = math.ceil(donation_portion * 2)
        else:
            qurban_obj.amount_to_donate = None
            qurban_obj.number_recipients = None
        donate_whole_calculated.append(qurban_obj)

    # calculation part donation
    for qurban_obj in donate_part:
        if qurban_obj.part_amount is not None:
            # 1/3 of each part untuk donation
            donation_portion = (1 / 3) * qurban_obj.part_amount
            qurban_obj.amount_to_donate = round(donation_portion, 2)

            # each 1 part = 5 recipients ni pun round jgk
            qurban_obj.number_recipients = math.ceil(donation_portion * 2)
        else:
            qurban_obj.amount_to_donate = None
            qurban_obj.number_recipients = None
        donate_part_calculated.append(qurban_obj)

    # data user yg tak donate meat
    non_donate_list = QurbanDonation.objects.filter(donate_meat=False)

    context = {
        'userinfo': userinfo,
        'donate_whole': donate_whole_calculated, # pass sekali dgn calculated values
        'donate_part': donate_part_calculated,   # pass sekali dgn calculated values
        'non_donate_list': non_donate_list
    }

    return render(request, "ajkqurbanlist.html", context)

def confirmdeletequrbanajk(request, id):
    qurban = get_object_or_404(QurbanDonation, id=id)
    return render(request, "ajkqurbandelete.html", {'qurban':qurban})

def deletequrbanajk(request, id):
    qurban = get_object_or_404(QurbanDonation, id=id)
    qurban.delete()
    messages.success(request, "Data successfully deleted.")
    return redirect('displayqurbanajk')

#GENERATE REPORT QURBAN
def reportqurban(request):

    month = request.GET.get('month')
    year = request.GET.get('year')

    donations = QurbanDonation.objects.all()

    if month and year:
        donations = donations.filter(pickup_date__month=month, pickup_date__year=year)

    whole_by_animal = defaultdict(int)
    part_amount_by_animal = defaultdict(int)

    for d in donations:
        animal = d.animal_type.strip() if d.animal_type else 'Unknown'
        if d.participation_type == 'whole':
            whole_by_animal[animal] += 1
        elif d.participation_type == 'part':
            part_amount_by_animal[animal] += d.part_amount or 0

    animal_types = set(whole_by_animal.keys()) | set(part_amount_by_animal.keys())
    animal_stats = []
    for animal in sorted(animal_types):
        whole = whole_by_animal.get(animal, 0)
        part = part_amount_by_animal.get(animal, 0)
        part_to_whole = part // 7
        part_remainder = part % 7

        if part_to_whole == 0:
            whole_equivalent = f"{part_remainder}/7" if part_remainder else "0"
        else:
            whole_equivalent = f"{part_to_whole}" if part_remainder == 0 else f"{part_to_whole} {part_remainder}/7"

        total_combined = whole + (part / 7)

        animal_stats.append({
            'animal': animal,
            'whole': whole,
            'part': part,
            'whole_equivalent_from_part': whole_equivalent,
            'total_combined_equivalent': round(total_combined, 2),
        })

    context = {

        "selected_month": month,
        "selected_year": year,
        "month_list": list(range(1, 13)),
        "year_list": [2023, 2024, 2025],
        "total_donations": donations.count(),
        "total_participants": donations.count(),

        "count_whole": donations.filter(participation_type='whole').count(),
        "count_part": donations.filter(participation_type='part').count(),
        "count_none": donations.filter(participation_type__isnull=True).count(),

        "animals_count": donations.values('animal_type').annotate(count=Count('id')),
        "animals_amount": donations.values('animal_type').annotate(
            total_whole=Sum('whole_amount'),
            total_part=Sum('part_amount')
        ),

        "donate_meat_stats": donations.values('donate_meat').annotate(count=Count('id')),
        "collection_method": donations.values('collection_meat_type').annotate(count=Count('id')),
        "pickup_schedule": donations.values('pickup_date', 'pickup_time').annotate(count=Count('id')),
        "location_stats": donations.values('location').annotate(count=Count('id')),
        "recipient_stats": donations.values('recipient_type').annotate(count=Count('id')),
        "payment_proof_stats": {
            "submitted": donations.exclude(payment_proof='').exclude(payment_proof__isnull=True).count(),
            "not_submitted": donations.filter(Q(payment_proof='') | Q(payment_proof__isnull=True)).count(),
        },

        "donor_contributions": donations.values('donor__name').annotate(
            total=Count('id'),
            whole=Sum('whole_amount'),
            part=Sum('part_amount')
        ),

        "animal_stats": animal_stats,
    }

    return render(request, 'qurbanreport.html', context)

#display report qurban for ajk
def reportqurbanajk(request):
    month = request.GET.get('month')
    year = request.GET.get('year')

    donations = QurbanDonation.objects.all()

    if month and year:
        donations = donations.filter(pickup_date__month=month, pickup_date__year=year)

    donations = QurbanDonation.objects.all()

    whole_by_animal = defaultdict(int)
    part_amount_by_animal = defaultdict(int)

    for d in donations:
        animal = d.animal_type.strip() if d.animal_type else 'Unknown'
        if d.participation_type == 'whole':
            whole_by_animal[animal] += 1
        elif d.participation_type == 'part':
            part_amount_by_animal[animal] += d.part_amount or 0

    animal_types = set(whole_by_animal.keys()) | set(part_amount_by_animal.keys())
    animal_stats = []
    for animal in sorted(animal_types):
        whole = whole_by_animal.get(animal, 0)
        part = part_amount_by_animal.get(animal, 0)
        part_to_whole = part // 7
        part_remainder = part % 7

        if part_to_whole == 0:
            whole_equivalent = f"{part_remainder}/7" if part_remainder else "0"
        else:
            whole_equivalent = f"{part_to_whole}" if part_remainder == 0 else f"{part_to_whole} {part_remainder}/7"

        total_combined = whole + (part / 7)

        animal_stats.append({
            'animal': animal,
            'whole': whole,
            'part': part,
            'whole_equivalent_from_part': whole_equivalent,
            'total_combined_equivalent': round(total_combined, 2),
        })

    context = {
        "selected_month": month,
        "selected_year": year,
        "month_list": list(range(1, 13)),
        "year_list": [2023, 2024, 2025],
        "total_donations": donations.count(),
        "total_participants": donations.count(),

        "count_whole": donations.filter(participation_type='whole').count(),
        "count_part": donations.filter(participation_type='part').count(),
        "count_none": donations.filter(participation_type__isnull=True).count(),

        "animals_count": donations.values('animal_type').annotate(count=Count('id')),
        "animals_amount": donations.values('animal_type').annotate(
            total_whole=Sum('whole_amount'),
            total_part=Sum('part_amount')
        ),

        "donate_meat_stats": donations.values('donate_meat').annotate(count=Count('id')),
        "collection_method": donations.values('collection_meat_type').annotate(count=Count('id')),
        "pickup_schedule": donations.values('pickup_date', 'pickup_time').annotate(count=Count('id')),
        "location_stats": donations.values('location').annotate(count=Count('id')),
        "recipient_stats": donations.values('recipient_type').annotate(count=Count('id')),
        "payment_proof_stats": {
            "submitted": donations.exclude(payment_proof='').exclude(payment_proof__isnull=True).count(),
            "not_submitted": donations.filter(Q(payment_proof='') | Q(payment_proof__isnull=True)).count(),
        },

        "donor_contributions": donations.values('donor__name').annotate(
            total=Count('id'),
            whole=Sum('whole_amount'),
            part=Sum('part_amount')
        ),

        "animal_stats": animal_stats,
    }

    return render(request, 'ajkqurbanreport.html', context)

#GENERATE REPORT INFA 
def reportinfa(request):
    month = request.GET.get('month')
    year = request.GET.get('year')

    donations = RamadhanDonation.objects.all()

    if month and year:
        donations = donations.filter(
        Q(sponsor_meal_date__month=month, sponsor_meal_date__year=year) |
        Q(akad_datetime__month=month, akad_datetime__year=year)
    )

    # General counts
    total_donations = donations.count()
    total_zakat = donations.filter(donation_type='zakat').count()
    total_general = donations.filter(donation_type='general').count()
    total_iftar = donations.filter(donation_type='iftar').count()

    # Zakat summary
    zakat_donations = donations.filter(donation_type='zakat')
    zakat_sum = zakat_donations.aggregate(total_zakat=Sum('zakat_amount'))['total_zakat'] or 0
    zakat_people = zakat_donations.aggregate(total_people=Sum('number_of_people'))['total_people'] or 0
    zakat_akad_types = zakat_donations.values('akad_type').annotate(count=Count('id'))

    # Zakat breakdown by amount category (7, 15, 22)
    zakat_breakdown = zakat_donations.values('zakat_amount').annotate(
        total_people=Sum('number_of_people'),
        donation_count=Count('id')
    ).filter(zakat_amount__in=[7, 15, 22]).order_by('zakat_amount')

    # Calculate total RM7, RM15, RM22 zakat amounts based on people count * amount
    rm7_total = 0
    rm15_total = 0
    rm22_total = 0
    for item in zakat_breakdown:
        if item['zakat_amount'] == 7:
            rm7_total = 7 * (item['total_people'] or 0)
        elif item['zakat_amount'] == 15:
            rm15_total = 15 * (item['total_people'] or 0)
        elif item['zakat_amount'] == 22:
            rm22_total = 22 * (item['total_people'] or 0)

    # General summary
    general_donations = donations.filter(donation_type='general')
    general_sum = general_donations.aggregate(total_general=Sum('general_amount'))['total_general'] or 0
    general_recipient_types = general_donations.values('recipient_type').annotate(count=Count('id'))

    # Iftar summary
    iftar_donations = donations.filter(donation_type='iftar')
    iftar_type_counts = iftar_donations.values('iftar_type').annotate(count=Count('id'))
    total_money_donations = iftar_donations.aggregate(total_money=Sum('money_amount'))['total_money'] or 0

    food_donations = iftar_donations.filter(iftar_type__iexact='food')
    meal_breakdown = food_donations.values('meal_name').annotate(count=Count('id'))
    location_counts = food_donations.values('location').annotate(count=Count('id'))
    delivery_methods = food_donations.values('delivery_type').annotate(count=Count('id'))

    context = {
        "selected_month": month,
        "selected_year": year,
        "month_list": list(range(1, 13)),
        "year_list": [2023, 2024, 2025],
        "total_donations": donations.count(),
        "total_donations": total_donations,

        # Counts by donation type
        "total_zakat": total_zakat,
        "total_general": total_general,
        "total_iftar": total_iftar,

        # Zakat details
        "zakat_sum": zakat_sum,
        "zakat_people": zakat_people,
        "zakat_akad_types": zakat_akad_types,
        "zakat_breakdown": zakat_breakdown,

        # Zakat totals by amount category
        "rm7_total": rm7_total,
        "rm15_total": rm15_total,
        "rm22_total": rm22_total,

        # General details
        "general_sum": general_sum,
        "general_recipient_types": general_recipient_types,

        # Iftar details
        "iftar_type_counts": iftar_type_counts,
        "total_money_donations": total_money_donations,
        "meal_breakdown": meal_breakdown,
        "location_counts": location_counts,
        "delivery_methods": delivery_methods,
    }

    return render(request, 'infareport.html', context)

#display report infa for ajk
def reportinfaajk(request):
    month = request.GET.get('month')
    year = request.GET.get('year')

    donations = RamadhanDonation.objects.all()

    if month and year:
        donations = donations.filter(
        Q(sponsor_meal_date__month=month, sponsor_meal_date__year=year) |
        Q(akad_datetime__month=month, akad_datetime__year=year)
    )

    # General counts
    total_donations = donations.count()
    total_zakat = donations.filter(donation_type='zakat').count()
    total_general = donations.filter(donation_type='general').count()
    total_iftar = donations.filter(donation_type='iftar').count()

    # Zakat summary
    zakat_donations = donations.filter(donation_type='zakat')
    zakat_sum = zakat_donations.aggregate(total_zakat=Sum('zakat_amount'))['total_zakat'] or 0
    zakat_people = zakat_donations.aggregate(total_people=Sum('number_of_people'))['total_people'] or 0
    zakat_akad_types = zakat_donations.values('akad_type').annotate(count=Count('id'))

    # Zakat breakdown by amount category (7, 15, 22)
    zakat_breakdown = zakat_donations.values('zakat_amount').annotate(
        total_people=Sum('number_of_people'),
        donation_count=Count('id')
    ).filter(zakat_amount__in=[7, 15, 22]).order_by('zakat_amount')

    # Calculate total RM7, RM15, RM22 zakat amounts based on people count * amount
    rm7_total = 0
    rm15_total = 0
    rm22_total = 0
    for item in zakat_breakdown:
        if item['zakat_amount'] == 7:
            rm7_total = 7 * (item['total_people'] or 0)
        elif item['zakat_amount'] == 15:
            rm15_total = 15 * (item['total_people'] or 0)
        elif item['zakat_amount'] == 22:
            rm22_total = 22 * (item['total_people'] or 0)

    # General summary
    general_donations = donations.filter(donation_type='general')
    general_sum = general_donations.aggregate(total_general=Sum('general_amount'))['total_general'] or 0
    general_recipient_types = general_donations.values('recipient_type').annotate(count=Count('id'))

    # Iftar summary
    iftar_donations = donations.filter(donation_type='iftar')
    iftar_type_counts = iftar_donations.values('iftar_type').annotate(count=Count('id'))
    total_money_donations = iftar_donations.aggregate(total_money=Sum('money_amount'))['total_money'] or 0

    food_donations = iftar_donations.filter(iftar_type__iexact='food')
    meal_breakdown = food_donations.values('meal_name').annotate(count=Count('id'))
    location_counts = food_donations.values('location').annotate(count=Count('id'))
    delivery_methods = food_donations.values('delivery_type').annotate(count=Count('id'))

    context = {
        "selected_month": month,
        "selected_year": year,
        "month_list": list(range(1, 13)),
        "year_list": [2023, 2024, 2025],
        "total_donations": donations.count(),
        "total_donations": total_donations,

        # Counts by donation type
        "total_zakat": total_zakat,
        "total_general": total_general,
        "total_iftar": total_iftar,

        # Zakat details
        "zakat_sum": zakat_sum,
        "zakat_people": zakat_people,
        "zakat_akad_types": zakat_akad_types,
        "zakat_breakdown": zakat_breakdown,

        # Zakat totals by amount category
        "rm7_total": rm7_total,
        "rm15_total": rm15_total,
        "rm22_total": rm22_total,

        # General details
        "general_sum": general_sum,
        "general_recipient_types": general_recipient_types,

        # Iftar details
        "iftar_type_counts": iftar_type_counts,
        "total_money_donations": total_money_donations,
        "meal_breakdown": meal_breakdown,
        "location_counts": location_counts,
        "delivery_methods": delivery_methods,
    }

    return render(request, 'ajkinfareport.html', context)

#add recipient
def addrecipient(request):
    if request.method == 'POST':
        Recipient.objects.create(
            recipientic=request.POST.get('recipientic'),
            name=request.POST.get('name'),
            age=int(request.POST.get('age', 0)),  # default 0 takut error
            recipient_type=request.POST.get('recipient_type'),
            address=request.POST.get('address'),
            phone=request.POST.get('phone'),
        )
        return redirect('displayrecipient')  

    return render(request, 'addrecipient.html')

#display recipient
def displayrecipient(request):
    recipients = Recipient.objects.all()
    return render(request, 'recipientlist.html', {'recipients': recipients})

#upd recipient kt admin
def updaterecipient(request, recipientic):
    recipient = get_object_or_404(Recipient, recipientic=recipientic)

    if request.method == 'POST':
        recipient.name = request.POST.get('name')
        recipient.phone = request.POST.get('phone')
        recipient.recipient_type = request.POST.get('recipient_type')
        recipient.age = request.POST.get('age')
        recipient.address = request.POST.get('address')
        recipient.save()
        messages.success(request, 'Recipient details updated successfully.')
        return redirect('displayrecipient') 

    return render(request, 'updaterecipient.html', {'recipient': recipient})

#confirm del recipient
def confirmdeleterecipient(request, recipientic):
    recipient = get_object_or_404(Recipient, recipientic=recipientic)
    return render(request, "confirmdeleterecipient.html", {'recipient':recipient})

#delete recipient
def deleterecipient(request, recipientic):
    recipient = get_object_or_404(Recipient, recipientic=recipientic)
    recipient.delete()
    messages.success(request, "Donation successfully deleted.")
    return redirect('displayrecipient')

#display recipient infa
def displayrecipientinfa(request):
    recipients = Recipient.objects.all()
    return render(request, 'ajkinfarecipient.html', {'recipients': recipients})

#display recipient qurban
def displayrecipientqurban(request):
    recipients = Recipient.objects.all()
    return render(request, 'ajkqurbanrecipient.html', {'recipients': recipients})

#simpan data
def get_current_task_from_session(request):
    current_task_id = request.session.get('current_task_id')
    task = DeliveryTask.objects.filter(taskID=current_task_id).first() if current_task_id else None
    return task, current_task_id


#display task for delivery worker
def newtask(request):
    import math
    from .models import DeliveryTask

    task, task_id = get_current_task_from_session(request)

    tasks = DeliveryTask.objects.filter(status="Available").select_related(
        'task_detail__donor', 'task_detail__recipient', 'task_detail__qurban', 'task_detail__donation'
    )

    for task_item in tasks:
        match = task_item.task_detail
        portion = 0

        if match.qurban:
            qurban = match.qurban
            if qurban.participation_type == 'whole' and qurban.whole_amount:
                total_parts = qurban.whole_amount * 7
                portion = (1 / 3) * total_parts
            elif qurban.participation_type == 'part' and qurban.part_amount:
                portion = (1 / 3) * qurban.part_amount

            task_item.qurban_portion = round(portion, 2)
            task_item.total_recipients = math.ceil(portion * 2)
            task_item.recipient_portion = round(portion / task_item.total_recipients if task_item.total_recipients else 0, 2)
            task_item.qurban_amount = qurban.whole_amount if qurban.participation_type == 'whole' else qurban.part_amount
            task_item.task_type = "Qurban"

        elif match.donation:
            donation = match.donation
            portion = donation.general_amount or 0
            task_item.qurban_portion = round(portion, 2)
            task_item.total_recipients = 1
            task_item.recipient_portion = round(portion, 2)
            task_item.qurban_amount = portion
            task_item.task_type = "Infa"

    qurban_tasks = [t for t in tasks if t.task_detail.qurban]
    infa_tasks = [t for t in tasks if t.task_detail.donation]

    return render(request, 'newtask.html', {
        'qurban_tasks': qurban_tasks,
        'infa_tasks': infa_tasks,
        'task_id': task_id,
        'task': task
    })


#accept task
def accepttask(request, task_id):
    import math
    task, current_task_id = get_current_task_from_session(request)

    task_obj = get_object_or_404(DeliveryTask, taskID=task_id)
    match = task_obj.task_detail

    if match.qurban:
        qurban = match.qurban
        portion = (1 / 3) * (qurban.whole_amount * 7) if qurban.participation_type == 'whole' else (1 / 3) * qurban.part_amount
        total_recipients = math.ceil(portion * 2)
        task_type = "Qurban"
    elif match.donation:
        portion = match.donation.general_amount or 0
        total_recipients = 1
        task_type = "Infa"
    else:
        portion = 0
        total_recipients = 0
        task_type = "Unknown"

    recipient_portion = round(portion / total_recipients if total_recipients else 0, 2)

    return render(request, 'accepttask.html', {
        'task': task_obj,
        'portion': round(portion, 2),
        'total_recipients': total_recipients,
        'recipient_portion': recipient_portion,
        'task_type': task_type,
        'task_id': current_task_id,
        'task_current': task  # renamed to avoid overwrite
    })


    
def confirmationtask(request, task_id):
    task = DeliveryTask.objects.filter(taskID=task_id).first()
    task_sidebar, task_id_sidebar = get_current_task_from_session(request)

    if request.method == 'POST' and task:
        task.status = "Not Available"
        task.review_status = "In Progress"
        task.save()

        request.session['current_task_id'] = task.taskID
        return redirect('currenttask', task_id=task.taskID)

    return render(request, 'confirmationtask.html', {
        'task': task,              
        'task_id': task_id_sidebar,  
        'sidebar_task': task_sidebar  
    })

#display current task
def currenttask(request, task_id):
    task = DeliveryTask.objects.filter(taskID=task_id).first()

    if not task:
        return render(request, "currenttask.html", {"error": "Task not found."})

    # Qurban portion logic
    portion = None
    if task.task_detail.qurban is not None:
        qurban = task.task_detail.qurban
        if qurban.participation_type == 'whole' and qurban.whole_amount:
            portion = (1 / 3) * (qurban.whole_amount * 7)
        elif qurban.participation_type == 'part' and qurban.part_amount:
            portion = (1 / 3) * qurban.part_amount
        else:
            portion = 0

    if request.method == 'POST':
        if task.review_status in ['Pending', 'Completed']:
            return render(request, "currenttask.html", {
                "task": task,
                "portion": round(portion, 2) if portion is not None else None,
                "task_id": task.taskID,
                "error": "Task already submitted or completed. You cannot submit again."
            })

        pickup_img = request.FILES.get('pickupImage')
        delivery_img = request.FILES.get('deliveryImage')

        if pickup_img:
            task.proof_pickup = pickup_img
        if delivery_img:
            task.proof_delivery = delivery_img

        # Correct assignment of DeliveryWorker using session's useric
        useric = request.session.get('worker_id')
        if useric:
            delivery_worker = get_object_or_404(DeliveryWorker, user__useric=useric)
            task.worker = delivery_worker

        task.review_status = "Pending"
        task.save()

        request.session['message'] = "Task submitted successfully and waiting for admin review."
        request.session['current_task_id'] = task.taskID
        return redirect('taskstatus')

    return render(request, 'currenttask.html', {
        'task': task,
        'portion': round(portion, 2) if portion is not None else None,
        'task_id': task.taskID,
    })

#display current task
def taskstatus(request):
    message = request.session.pop('message', None)
    task, task_id = get_current_task_from_session(request)
    show_current_task_link = task and task.review_status != "Complete"

    return render(request, "taskstatus.html", {
        'task': task,
        'task_id': task_id if show_current_task_link else None,
        'show_current_task_link': show_current_task_link,
        'message': message
    })


#display task history
def taskhistory(request):
    useric = request.session.get('worker_id')
    if not useric:
        return render(request, "taskhistory.html", {
            "error": "You are not logged in as a delivery worker.",
            "tasks": [],
            "task": None,
            "task_id": None
        })

    delivery_worker = get_object_or_404(DeliveryWorker, user__useric=useric)
    tasks = DeliveryTask.objects.filter(worker=delivery_worker).order_by('-taskID')

    current_task, current_task_id = get_current_task_from_session(request)

    return render(request, "taskhistory.html", {
        "tasks": tasks,
        "task": current_task,
        "task_id": current_task_id
    })


#review task for admin
def reviewtask(request):
    all_tasks = DeliveryTask.objects.filter(review_status="Pending")
    qurban_tasks = [task for task in all_tasks if task.task_detail.qurban]
    infa_tasks = [task for task in all_tasks if task.task_detail.donation]

    return render(request, "reviewtask.html", {
        "qurban_tasks": qurban_tasks,
        "infa_tasks": infa_tasks,
    })

#complete for admin approval
def marktaskcomplete(request, task_id):
    if request.method == 'POST':
        task = DeliveryTask.objects.filter(taskID=task_id).first()
        if task:
            task.review_status = "Complete" #review utk task siap dah ke belum
            task.status = "Completed" #tukar ni patutnya available ke tak utk delivery worker
            task.save()

            request.session['current_task_id'] = None

    return redirect('reviewtask')

#add ajk
def addajk(request):
    if request.method == 'POST':
        role = request.POST['role']
        user = MosqueCommittee.objects.create(
            useric=request.POST['useric'],
            name=request.POST['name'],
            age=int(request.POST['age']),
            address=request.POST['address'],
            phone=request.POST['phone'],
            email=request.POST['email'],
            password=request.POST['password'],
            role=role,
        )

        #save ikut user role (masukkan dlm table)
        if role == 'Ramadhan Committee':
            RamadhanCommittee.objects.create(user=user)
        elif role == 'Qurban Committee':
            QurbanCommittee.objects.create(user=user)
        elif role == 'Delivery Worker':
            DeliveryWorker.objects.create(user=user)

        return redirect('displayajk')
    return render(request, 'addajk.html')

#display ajk
def displayajk(request):
    members = MosqueCommittee.objects.all().order_by('name')
    return render(request, 'ajklist.html', {'members': members})

#delete ajk
def confirmdeleteajk(request, useric):
    member = get_object_or_404(MosqueCommittee, useric=useric)
    return render(request, "confirmdeleteajk.html", {'member':member})

def deleteajk(request, useric):
    member = get_object_or_404(MosqueCommittee, useric=useric)
    member.delete()
    messages.success(request, "Donation successfully deleted.")
    return redirect('displayajk')

#update ajk
def updateajk(request, useric):
    member = get_object_or_404(MosqueCommittee, useric=useric)

    if request.method == 'POST':
        member.name = request.POST.get('name')
        member.phone = request.POST.get('phone')
        member.email = request.POST.get('email')
        member.role = request.POST.get('role')
        member.age = request.POST.get('age')
        member.password = request.POST.get('password')
        member.address = request.POST.get('address')
        member.save()
        messages.success(request, 'Committee member updated successfully.')
        return redirect('displayajk') 

    return render(request, 'updateajk.html', {'member': member})

#display committee for infa ajk
def displayajkinfa(request):
    members = MosqueCommittee.objects.all().order_by('name')
    return render(request, 'ajkinfacomittee.html', {'members': members})

#display committee for qurban ajk
def displayajkqurban(request):
    members = MosqueCommittee.objects.all().order_by('name')
    return render(request, 'ajkqurbancommittee.html', {'members': members})

#matching admin
def recipientmatching(request):
    assigned_qurban_ids = DonationRecipientMatch.objects.filter(
        status="Assigned", qurban__isnull=False
    ).values_list("qurban_id", flat=True)

    assigned_ramadhan_ids = DonationRecipientMatch.objects.filter(
        status="Assigned", donation__isnull=False
    ).values_list("donation_id", flat=True)

    qurban_whole_donate_list = QurbanDonation.objects.filter(
        donate_meat=True,
        participation_type='whole'
    ).exclude(id__in=assigned_qurban_ids).select_related('donor')

    qurban_part_donate_list = QurbanDonation.objects.filter(
        donate_meat=True,
        participation_type='part'
    ).exclude(id__in=assigned_qurban_ids).select_related('donor')

    for qurban_obj in qurban_whole_donate_list:
        if qurban_obj.whole_amount:
            parts = qurban_obj.whole_amount * 7
            portion = (1 / 3) * parts
            qurban_obj.amount_to_donate = round(portion, 2)
            qurban_obj.number_recipients = math.ceil(portion * 2)
        else:
            qurban_obj.amount_to_donate = None
            qurban_obj.number_recipients = None

    for qurban_obj in qurban_part_donate_list:
        if qurban_obj.part_amount:
            portion = (1 / 3) * qurban_obj.part_amount
            qurban_obj.amount_to_donate = round(portion, 2)
            qurban_obj.number_recipients = math.ceil(portion * 2)
        else:
            qurban_obj.amount_to_donate = None
            qurban_obj.number_recipients = None

    general_ramadhan_donate_list = RamadhanDonation.objects.filter(
        donation_type='general'
    ).exclude(id__in=assigned_ramadhan_ids).select_related('donor')

    matched_qurban = DonationRecipientMatch.objects.filter(qurban__isnull=False).values_list('recipient__recipientic', flat=True)
    matched_ramadhan = DonationRecipientMatch.objects.filter(donation__isnull=False).values_list('recipient__recipientic', flat=True)

    recipients = Recipient.objects.exclude(recipientic__in=matched_qurban).exclude(recipientic__in=matched_ramadhan)

    if request.method == "POST":
        if 'qurban_submit' in request.POST:
            useric = request.POST.get("qurban_donor_ic")
            recipient_ic = request.POST.get(f"recipient_{useric}")
            status = request.POST.get(f"status_{useric}")
            participation_type = request.POST.get(f"participation_type_{useric}")

            qurban_donation_obj = QurbanDonation.objects.filter(
                donor__useric=useric,
                donate_meat=True,
                participation_type=participation_type
            ).first()

            if qurban_donation_obj:
                donor_obj = qurban_donation_obj.donor
                recipient_obj = Recipient.objects.filter(recipientic=recipient_ic).first() if recipient_ic else None

                DonationRecipientMatch.objects.update_or_create(
                    qurban=qurban_donation_obj,
                    defaults={
                        'donor': donor_obj,
                        'recipient': recipient_obj,
                        'status': status,
                        'donation': None
                    }
                )

        elif 'ramadhan_submit' in request.POST:
            useric = request.POST.get("ramadhan_donor_ic")
            recipient_ic = request.POST.get(f"general_recipient_{useric}")
            status = request.POST.get(f"general_status_{useric}")

            ramadhan_general_donation_obj = RamadhanDonation.objects.filter(
                donor__useric=useric,
                donation_type='general'
            ).first()

            if ramadhan_general_donation_obj:
                donor_obj = ramadhan_general_donation_obj.donor
                recipient_obj = Recipient.objects.filter(recipientic=recipient_ic).first() if recipient_ic else None

                DonationRecipientMatch.objects.update_or_create(
                    donation=ramadhan_general_donation_obj,
                    defaults={
                        'donor': donor_obj,
                        'recipient': recipient_obj,
                        'status': status,
                        'qurban': None
                    }
                )

        return redirect('recipientmatching')

    return render(request, "recipientmatch.html", {
        "qurban_whole_donate_list": qurban_whole_donate_list,
        "qurban_part_donate_list": qurban_part_donate_list,
        "general_donate_list": general_ramadhan_donate_list,
        "recipients": recipients,
    })


def recipientform(request, donor_ic, recipient_type):
    donor = get_object_or_404(Donor, useric=donor_ic)

    # Try to get Qurban donation first
    donation = QurbanDonation.objects.filter(
        donor=donor,
        recipient_type=recipient_type,
        donate_meat=True,
        assigned_recipient__isnull=True
    ).first()

    if donation:
        assigned_ids = DonationRecipientMatch.objects.values_list('recipient__recipientic', flat=True)
        recipients = Recipient.objects.filter(
            recipient_type=recipient_type
        ).exclude(recipientic__in=assigned_ids)

        return render(request, "recipientform.html", {
            "donor": donor,
            "donation": donation,
            "recipients": recipients
        })

    # If not Qurban, try to get Ramadhan donation (Infa)
    donation = RamadhanDonation.objects.filter(
        donor=donor,
        recipient_type=recipient_type,
        donation_type="general"
    ).first()

    if donation:
        assigned_ids = DonationRecipientMatch.objects.values_list('recipient__recipientic', flat=True)
        recipients = Recipient.objects.filter(
            recipient_type=recipient_type
        ).exclude(recipientic__in=assigned_ids)

        return render(request, "recipientform.html", {
            "donor": donor,
            "donation": donation,
            "recipients": recipients
        })

    return render(request, "recipientform.html", {
        "donor": donor,
        "error": "No available donation found to assign."
    })

#nak buat automated task id 
from django.db.models import Max
def generate_new_task_id():
    last_task = DonationRecipientMatch.objects.aggregate(
        max_id=Max('task_id')
    )['max_id']

    if last_task and last_task.startswith("T"):
        last_num = int(last_task[1:])
        new_num = last_num + 1
    else:
        new_num = 1

    return f"T{new_num:03d}"

def processassignmentall(request):
    if request.method == "POST":
        donor_ic = request.POST.get("donor_ic")
        recipient_ics = request.POST.getlist("assigned_recipient_ic")
        donor = get_object_or_404(Donor, useric=donor_ic)

        task_id = generate_new_task_id()  

        # Qurban part
        donation = QurbanDonation.objects.filter(
            donor=donor,
            donate_meat=True,
            assigned_recipient__isnull=True
        ).first()

        if donation:
            for recipient_ic in recipient_ics:
                recipient = get_object_or_404(Recipient, recipientic=recipient_ic)

                match = DonationRecipientMatch.objects.create(
                    donor=donor,
                    recipient=recipient,
                    qurban=donation,
                    status="Assigned",
                    task_id=task_id
                )

                DeliveryTask.objects.create(
                    task_detail=match,
                    status="Available"
                )

            if len(recipient_ics) >= (donation.number_recipients or 1):
                donation.assigned_recipient = recipient
                donation.save()

            return redirect("recipientmatching")

        # Ramadhan (infa) part
        donation = RamadhanDonation.objects.filter(
            donor=donor,
            donation_type="general"
        ).first()

        if donation:
            for recipient_ic in recipient_ics:
                recipient = get_object_or_404(Recipient, recipientic=recipient_ic)

                match = DonationRecipientMatch.objects.create(
                    donor=donor,
                    recipient=recipient,
                    donation=donation,
                    status="Assigned",
                    task_id=task_id
                )

                DeliveryTask.objects.create(
                    task_detail=match,
                    status="Available"
                )

            return redirect("recipientmatching")

        return render(request, "recipientform.html", {
            "donor": donor,
            "error": "No valid donation found."
        })



#matching for infa ajk
def infaajkmatching(request):
    general_ramadhan_donate_list = RamadhanDonation.objects.filter(donation_type='general').select_related('donor')

    # Get all matches related to general donations
    ramadhan_general_matches = DonationRecipientMatch.objects.filter(
        donation__in=general_ramadhan_donate_list
    ).select_related('recipient', 'donor', 'donation')

    # Map donation ID -> match
    ramadhan_general_match_dict = {match.donation.id: match for match in ramadhan_general_matches if match.donation}

    # Add match to donation object
    for donation in general_ramadhan_donate_list:
        donation.match = ramadhan_general_match_dict.get(donation.id)

    # Filter out donations that are already matched and assigned
    unassigned_donations = [
        donation for donation in general_ramadhan_donate_list
        if not donation.match or donation.match.status != 'Assigned'
    ]

    return render(request, "ajkinfamatching.html", {
        "general_donate_list": unassigned_donations,
    })

def infaform(request, donor_ic, recipient_type):
    donor = get_object_or_404(Donor, useric=donor_ic)

    donation = RamadhanDonation.objects.filter(
        donor=donor,
        recipient_type__iexact=recipient_type,
        donation_type="general"
    ).first()

    if not donation:
        return render(request, "infarecipientform.html", {
            "donor": donor,
            "recipient_type": recipient_type,
            "error": "No donation found or already assigned."
        })

    # Get all recipient ICs that have already been matched
    assigned_recipient_ics = DonationRecipientMatch.objects.values_list('recipient__recipientic', flat=True)

    # Only show unassigned recipients for the same type
    recipients = Recipient.objects.filter(
        recipient_type__iexact=recipient_type
    ).exclude(
        recipientic__in=assigned_recipient_ics
    )

    return render(request, "infarecipientform.html", {
        "donor": donor,
        "donation": donation,
        "recipients": recipients,
        "recipient_type": recipient_type,
    })

def processassignmentinfa(request):
    if request.method == "POST":
        donor_ic = request.POST.get("donor_ic")
        recipient_ic = request.POST.get("assigned_recipient_ic")  # fixed: single value

        donor = get_object_or_404(Donor, useric=donor_ic)
        task_id = generate_new_task_id()

        donation = RamadhanDonation.objects.filter(
            donor=donor,
            donation_type="general"
        ).first()

        if not donation or not recipient_ic:
            return render(request, "infarecipientform.html", {
                "donor": donor,
                "error": "Missing recipient or donation to assign."
            })

        recipient = get_object_or_404(Recipient, recipientic=recipient_ic)

        # Check if already assigned to prevent duplicates
        already_assigned = DonationRecipientMatch.objects.filter(donation=donation).exists()
        if already_assigned:
            return redirect("infaajkmatching")

        # Create the match
        match = DonationRecipientMatch.objects.create(
            donor=donor,
            recipient=recipient,
            donation=donation,
            status="Assigned",
            task_id=task_id
        )

        # Create delivery task
        DeliveryTask.objects.create(
            task_detail=match,
            status="Available"
        )

        return redirect("infaajkmatching")


#matching for qurban ajk
def qurbanmatching(request):
    # Filter only unassigned ones first
    qurban_whole_donate_list = QurbanDonation.objects.filter(
        donate_meat=True,
        participation_type='whole',
        assigned_recipient__isnull=True,
    ).select_related('donor')

    qurban_part_donate_list = QurbanDonation.objects.filter(
        donate_meat=True,
        participation_type='part',
        assigned_recipient__isnull=True,
    ).select_related('donor')

    # Calculate for whole donations
    for qurban_obj in qurban_whole_donate_list:
        if qurban_obj.whole_amount:
            parts = qurban_obj.whole_amount * 7
            portion = (1 / 3) * parts
            qurban_obj.amount_to_donate = round(portion, 2)
            qurban_obj.number_recipients = math.ceil(portion * 2)
        else:
            qurban_obj.amount_to_donate = None
            qurban_obj.number_recipients = None

    # Calculate for part donations
    for qurban_obj in qurban_part_donate_list:
        if qurban_obj.part_amount:
            portion = (1 / 3) * qurban_obj.part_amount
            qurban_obj.amount_to_donate = round(portion, 2)
            qurban_obj.number_recipients = math.ceil(portion * 2)
        else:
            qurban_obj.amount_to_donate = None
            qurban_obj.number_recipients = None

    return render(request, "ajkqurbanmatching.html", {
        "qurban_whole_donate_list": qurban_whole_donate_list,
        "qurban_part_donate_list": qurban_part_donate_list,
    })

def qurbanform(request, donor_ic, recipient_type):
    donor = get_object_or_404(Donor, useric=donor_ic)

    # Get donation
    donation = QurbanDonation.objects.filter(
        donor=donor,
        recipient_type=recipient_type,
        donate_meat=True,
        assigned_recipient__isnull=True
    ).first()

    if not donation:
        return render(request, "qurbanrecipientform.html", {
            "donor": donor,
            "recipient_type": recipient_type,
            "error": "No donation found or already assigned."
        })

    number_recipients = donation.number_recipients or 1

    # Get ALL unassigned recipients of this type (don't limit here)
    assigned_recipient_ids = DonationRecipientMatch.objects.values_list('recipient__recipientic', flat=True)
    recipients = Recipient.objects.filter(
        recipient_type=recipient_type
    ).exclude(
        recipientic__in=assigned_recipient_ids
    )

    return render(request, "qurbanrecipientform.html", {
        "donor": donor,
        "donation": donation,
        "recipients": recipients,
        "recipient_type": recipient_type,
    })

def processassignment(request):
    if request.method == "POST":
        donor_ic = request.POST.get("donor_ic")
        recipient_ics = request.POST.getlist("assigned_recipient_ic")
      

        donor = get_object_or_404(Donor, useric=donor_ic)
        task_id = generate_new_task_id()  

        # Get donation object
        donation = QurbanDonation.objects.filter(donor=donor, assigned_recipient__isnull=True).first()
        if not donation:
            return render(request, "qurbanrecipientform.html", {
                "donor": donor,
                "error": "No available donation found to assign."
            })

        for recipient_ic in recipient_ics:
            recipient = get_object_or_404(Recipient, recipientic=recipient_ic)

            # Create match
            match = DonationRecipientMatch.objects.create(
                donor=donor,
                recipient=recipient,
                qurban=donation,
                status="Assigned",
                task_id=task_id
            )

            # Create delivery task
            DeliveryTask.objects.create(
                task_detail=match,
                status="Available"
            )

        # Optional: mark donation as assigned if fully used
        if len(recipient_ics) >= (donation.number_recipients or 1):
            donation.assigned_recipient = recipient  # or set to None
            donation.save()

        return redirect("qurbanmatching")