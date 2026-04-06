from django.urls import path
from . import views

urlpatterns = [
    path('create/', views.create_advert, name='create_advert'),
    path('search/', views.search, name='search'),
    path('my-applications/', views.my_applications, name='my_applications'),
    path('my-proposals/', views.my_proposals, name='my_proposals'),
    path('my-contracts/', views.my_contracts, name='my_contracts'),
    path('my-jobs/', views.my_jobs, name='my_jobs'),
    path('<uuid:advert_id>/', views.get_advert, name='job_advert'),
    path('<uuid:advert_id>/apply/', views.apply_to_advert, name='apply_for_job'),
    path('<uuid:advert_id>/propose/', views.submit_proposal, name='submit_proposal'),
    path('<uuid:advert_id>/applications/', views.advert_applications, name='advert_applications'),
    path('<uuid:advert_id>/proposals/', views.advert_proposals, name='advert_proposals'),
    path('<uuid:job_application_id>/decide/', views.decide, name='decide'),
    path('proposals/<uuid:proposal_id>/decide/', views.decide_proposal, name='decide_proposal'),
    path('contracts/<uuid:contract_id>/', views.contract_detail, name='contract_detail'),
    path('contracts/<uuid:contract_id>/milestones/', views.add_milestone, name='add_milestone'),
    path('contracts/<uuid:contract_id>/messages/', views.send_contract_message, name='send_contract_message'),
    path('contracts/<uuid:contract_id>/complete/', views.complete_contract, name='complete_contract'),
    path('contracts/<uuid:contract_id>/review/', views.submit_review, name='submit_review'),
    path('<uuid:advert_id>/update/', views.update_advert, name='update_advert'),
    path('<uuid:advert_id>/delete/', views.delete_advert, name='delete_advert'),
]
