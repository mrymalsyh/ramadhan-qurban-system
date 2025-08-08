from django.urls import path
from . import views


urlpatterns = [

    #login
    path("login/", views.login, name="login"),

    #generate pdf receipt infa
    path('receipt/view/<int:donation_id>/', views.infareceipt, name='infareceipt'),
    path('receipt/download/<int:donation_id>/', views.download_receipt_pdf, name='download_receipt_pdf'),
    path('receiptqurban/view/<int:qurban_id>/', views.qurbanreceipt, name='qurbanreceipt'),
    path('receiptqurban/download/<int:qurban_id>/', views.download_receipt_pdf_qurban, name='download_receipt_pdf_qurban'),


    #generate report for admin
    path("infareportprint/", views.infareportprint, name="infareportprint"),
    path("qurbanreportprint/", views.qurbanreportprint, name="qurbanreportprint"),

    #generate report for ajk
    path("printinfareport/", views.printinfareport, name="printinfareport"),
    path("printqurbanreport/", views.printqurbanreport, name="printqurbanreport"),
    
    #logout 
    path("logoutadmin/", views.logoutadmin, name="logoutadmin"),
    path("logoutinfa/", views.logoutinfa, name="logoutinfa"),
    path("logoutqurban/", views.logoutqurban, name="logoutqurban"),
    path("logoutdelivery/", views.logoutdelivery, name="logoutdelivery"),

    #mainpage 
    path("mainpage/", views.mainpage, name="mainpage"),

    #superadmin mainpage
    path("adminmainpage/", views.adminmainpage, name="adminmainpage"),

    #infa ajk mainpage
    path("infaajkmainpage/", views.infamainpage, name="infaajkmainpage"),

    #qurban ajk mainpage
    path("qurbanajkmainpage/", views.qurbanmainpage, name="qurbanajkmainpage"),

    #delivery worker mainpage
    path("deliverymainpage/", views.deliverymainpage, name="deliverymainpage"),

    #registering infa - donor
    path("registerinfa/", views.registerinfa, name="registerinfa"),
    path('submit_infa/', views.submit_infa, name='submit_infa'),

    #display infa - ajk
    path('displayinfa/', views.displayinfa, name='displayinfa'),
    path('displayinfaajk/', views.displayinfaajk, name='displayinfaajk'),

    #register qurban - donor
    path("registerqurban/", views.registerqurban, name="registerqurban"),
    path('submit_qurban/', views.submit_qurban, name='submit_qurban'),

    #display qurban - ajk
    path('displayqurban/', views.displayqurban, name='displayqurban'),
    path('displayqurbanajk/', views.displayqurbanajk, name='displayqurbanajk'),

    #generate report
    path('reportqurban/', views.reportqurban, name='reportqurban'),
    path('reportinfa/', views.reportinfa, name='reportinfa'),
    path('reportinfaajk/', views.reportinfaajk, name='reportinfaajk'),
    path('reportqurbanajk/', views.reportqurbanajk, name='reportqurbanajk'),

    #add recipient
    path('addrecipient/', views.addrecipient, name='addrecipient'),

    #display recipient
    path('displayrecipient/', views.displayrecipient, name='displayrecipient'),
    path('displayrecipientinfa/', views.displayrecipientinfa, name='displayrecipientinfa'),
    path('displayrecipientqurban/', views.displayrecipientqurban, name='displayrecipientqurban'),

    #display ajk
    path('displayajk/', views.displayajk, name='displayajk'),
    path('displayajkinfa/', views.displayajkinfa, name='displayajkinfa'),
    path('displayajkqurban/', views.displayajkqurban, name='displayajkqurban'),

    #add ajk
    path('addajk/', views.addajk, name='addajk'),

    #qurbanrecipientmatching
    path('recipientmatching/', views.recipientmatching, name='recipientmatching'),
    path('infaajkmatching/', views.infaajkmatching, name='infaajkmatching'),
    path('qurbanmatching/', views.qurbanmatching, name='qurbanmatching'),

    #new task
    path('newtask/', views.newtask, name='newtask'),

    #current task
    path('currenttask/<str:task_id>/', views.currenttask, name='currenttask'),

    #task status
    path('taskstatus/', views.taskstatus, name='taskstatus'),

    #task history
    path('taskhistory/', views.taskhistory, name='taskhistory'),

    #hantar matching form
    path('processassignment/', views.processassignment, name='processassignment'),
    path('recipient/<str:donor_ic>/<str:recipient_type>/', views.qurbanform, name='qurbanform'),
    path('processassignmentinfa/', views.processassignmentinfa, name='processassignmentinfa'),
    path('infaform/<str:donor_ic>/<str:recipient_type>/', views.infaform, name='infaform'),
    path('recipientform/<str:donor_ic>/<str:recipient_type>/', views.recipientform, name='recipientform'),
    path('processassignmentall/', views.processassignmentall, name='processassignmentall'),


    #accept task
    path('accepttask/<str:task_id>/', views.accepttask, name='accepttask'),
    path('confirmationtask/<str:task_id>/', views.confirmationtask, name='confirmationtask'),

    #review task by admin
    path('reviewtask/', views.reviewtask, name='reviewtask'),
    path('marktaskcomplete/<str:task_id>/', views.marktaskcomplete, name='marktaskcomplete'),

    #delete infa
    path('confirmdelete/<int:id>/', views.confirmdelete, name='confirmdelete'),
    path('delete/<int:id>/', views.deletedonation, name='deletedonation'),
    path('confirmdeleteinfa/<int:id>/', views.confirmdeleteinfa, name='confirmdeleteinfa'),
    path('deleteinfa/<int:id>/', views.deletedonationinfa, name='deletedonationinfa'),

    #delete qurban
    path('confirmdeletequrban/<int:id>/', views.confirmdeletequrban, name='confirmdeletequrban'),
    path('deletequrban/<int:id>/', views.deletequrban, name='deletequrban'),
    path('confirmdeletequrbanajk/<int:id>/', views.confirmdeletequrbanajk, name='confirmdeletequrbanajk'),
    path('deletequrbanajk/<int:id>/', views.deletequrbanajk, name='deletequrbanajk'),

    #delete recipient
    path('confirmdeleterecipient/<str:recipientic>/', views.confirmdeleterecipient, name='confirmdeleterecipient'),
    path('deleterecipient/<str:recipientic>/', views.deleterecipient, name='deleterecipient'),

    #delete ajk
    path('confirmdeleteajk/<str:useric>/', views.confirmdeleteajk, name='confirmdeleteajk'),
    path('deleteajk/<str:useric>/', views.deleteajk, name='deleteajk'),

    #update ajk
    path('updateajk/<str:useric>/', views.updateajk, name='updateajk'),

    #update recipient
    path('updaterecipient/<str:recipientic>/', views.updaterecipient, name='updaterecipient')

]
