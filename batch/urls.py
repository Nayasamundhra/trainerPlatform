from django.urls import path
from . import views
from trainer.views import *

urlpatterns = [
    path('receive-data/', views.receive_data, name='receive_data'),
    path('feedback/', views.feedback_view, name='feedback'),
    path('feedback/qr/', views.qr_page_view, name='qr_page'),
    path("redirect/", post_login_redirect,  name = 'redirect'),
    path("feedback-report/",views.feedback_report , name = 'feedback_report'),
    path("export-feedback-report-csv/",views.export_feedback_report_csv , name = 'export_feedback_report_csv'),
    path("feedback/aggregations/", views.feedback_aggregations, name="feedback_aggregations"),
    path("feedback/rating-report/", views.rating_report, name="rating_report"),
    path("feedback/rating_report/export_csv/", views.rating_report_csv, name="rating_report_csv"),
]

