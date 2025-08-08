from django.db import models

# Create your models here.

class MosqueCommittee(models.Model):
    useric = models.CharField(max_length=18, primary_key=True)
    name = models.TextField(max_length=100) 
    age = models.PositiveSmallIntegerField(default=0)
    address = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    email = models.CharField(max_length=50)
    password = models.CharField(max_length=10)
    role = models.TextField(max_length=50)  # 'Ramadhan Committee', 'Qurban Committee', 'Delivery Worker', 'Admin'

#List of users
class Donor(models.Model):
    useric = models.CharField(max_length=18, primary_key=True)
    name = models.TextField(max_length=100, blank=True, null=True) 
    phone = models.CharField(max_length=20)
    email = models.CharField(max_length=50)

class Admin(models.Model):
    user = models.ForeignKey('MosqueCommittee', on_delete=models.CASCADE, null=True)

class RamadhanCommittee(models.Model):
    user = models.ForeignKey('MosqueCommittee', on_delete=models.CASCADE, null=True)

class QurbanCommittee(models.Model):
    user = models.ForeignKey('MosqueCommittee', on_delete=models.CASCADE, null=True)

class DeliveryWorker(models.Model):
    user = models.ForeignKey('MosqueCommittee', on_delete=models.CASCADE, null=True)
    availability = models.CharField(max_length=20, default="Available")

class RamadhanDonation(models.Model):
    donor = models.ForeignKey(Donor, on_delete=models.CASCADE, null=True)
    donation_type = models.CharField(max_length=20)  # 'zakat', 'general', 'iftar'

    # Zakat
    akad_type = models.CharField(max_length=10, blank=True, null=True)
    akad_datetime = models.DateTimeField(blank=True, null=True)
    zakat_amount = models.IntegerField(blank=True, null=True)
    number_of_people = models.PositiveIntegerField(blank=True, null=True)
    zakat_proof = models.ImageField(upload_to='proofs/zakat/', blank=True, null=True)

    # General
    recipient_type = models.CharField(max_length=20, blank=True, null=True)
    general_amount = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    general_proof = models.ImageField(upload_to='proofs/general/', blank=True, null=True)

    # Iftar 
    iftar_type = models.CharField(max_length=10, blank=True, null=True)  # 'food' or 'money'
    sponsor_meal_date = models.DateField(blank=True, null=True)

    #Iftar food
    meal_name = models.CharField(max_length=50, blank=True, null=True)
    ingredients = models.CharField(max_length=300, blank=True, null=True)
    meal_type = models.TextField(max_length=20, blank=True, null=True)
    packaging_type = models.CharField(max_length=50, blank=True, null=True)
    delivery_type = models.CharField(max_length=10, blank=True, null=True)
    delivery_time = models.TimeField(blank=True, null=True)
    location = models.CharField(max_length=100, blank=True, null=True)

    #Iftar moeny
    money_amount = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    iftar_proof = models.ImageField(upload_to='proofs/iftar/', blank=True, null=True)

class QurbanDonation(models.Model):
    donor = models.ForeignKey('Donor', on_delete=models.CASCADE, null=True)
    name = models.CharField(max_length=100, null=True)
    address = models.CharField(max_length=200, null=True)
    animal_type = models.TextField(max_length=50)
    participation_type = models.CharField(max_length=50) #whole or part
    whole_amount = models.PositiveSmallIntegerField(null=True)
    part_amount = models.PositiveSmallIntegerField(null=True) #1-7
    donate_meat = models.BooleanField(default=False)
    recipient_type = models.CharField(max_length=50, null=True)
    amount_to_donate = models.PositiveSmallIntegerField(null=True, blank=True)
    number_recipients = models.PositiveSmallIntegerField(null=True, blank=True)
    collection_meat_type = models.CharField(max_length=50) #self pickup or mosque delivered
    pickup_date = models.DateField(blank=True,null=True)
    pickup_time = models.TimeField(blank=True,null=True)
    location = models.CharField(max_length=100, blank=True, null=True)
    payment_proof = models.ImageField(upload_to='payment_proofs/', blank=True, null=True)
    assigned_recipient = models.ForeignKey('Recipient', on_delete=models.CASCADE, null=True)
    total_price = models.PositiveIntegerField(null=True, blank=True)



# Delivery
class DeliveryTask(models.Model):
    taskID = models.AutoField(primary_key=True)
    task_detail = models.ForeignKey('DonationRecipientMatch', on_delete=models.CASCADE, null=True)
    proof_pickup = models.ImageField(upload_to='proofs/pickup/', null=True, blank=True)
    proof_delivery = models.ImageField(upload_to='proofs/delivery/', null=True, blank=True)
    status = models.TextField(max_length=50, default="Available")
    worker = models.ForeignKey('DeliveryWorker', on_delete=models.CASCADE, null=True)
    review_status = models.CharField(max_length=20, default="Pending")

# Recipients & Matching
class Recipient(models.Model):
    recipientic = models.CharField(max_length=18, primary_key=True)
    name = models.TextField(max_length=100)
    age = models.PositiveSmallIntegerField(default=0)
    recipient_type = models.CharField(max_length=50)
    address = models.CharField(max_length=200)
    phone = models.CharField(max_length=20)

class DonationRecipientMatch(models.Model):
    donor = models.ForeignKey('Donor', on_delete=models.CASCADE, null=True)
    recipient = models.ForeignKey('Recipient', on_delete=models.CASCADE, null=True) #ni tukar jadi standalone sbb nak referkan dkt delivery
    donation = models.ForeignKey('RamadhanDonation', on_delete=models.CASCADE, null=True, blank=True)
    qurban = models.ForeignKey('QurbanDonation', on_delete=models.CASCADE, null=True, related_name='matches')
    status = models.CharField(max_length=20, blank=True, null=True)
    task_id = models.CharField(max_length=100, null=True, blank=True) 
