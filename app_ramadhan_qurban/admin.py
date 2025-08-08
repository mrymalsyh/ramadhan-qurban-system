from django.contrib import admin
from .models import MosqueCommittee, Donor, RamadhanCommittee, QurbanCommittee, RamadhanDonation, QurbanDonation, DeliveryTask, Recipient, DonationRecipientMatch, DeliveryWorker, Admin
# Register your models here.

admin.site.register(MosqueCommittee)
admin.site.register(Donor)
admin.site.register(RamadhanCommittee)
admin.site.register(QurbanCommittee)
admin.site.register(RamadhanDonation)
admin.site.register(QurbanDonation)
admin.site.register(DeliveryTask)
admin.site.register(Recipient)
admin.site.register(DonationRecipientMatch)
admin.site.register(DeliveryWorker)
admin.site.register(Admin)