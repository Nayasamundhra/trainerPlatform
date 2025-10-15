from trainer.views import custom_login
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path , include
from evaluation.urls import *
#from zoom.urls1 import *
from trainer.views import home
from trainer.urls import *
urlpatterns = [
    path('', custom_login, name='custom_login'),
    path('password-reset/',auth_views.PasswordResetView.as_view(),name='password_reset'),
    path('admin/', admin.site.urls),
    path('logout/',auth_views.LogoutView.as_view(next_page='/'),name='logout'),
    path('evaluation/',include('evaluation.urls')),
#    path('zoom/',include('zoom.urls')),
    path('trainer/',include("trainer.urls")),
    path('batch/',include("batch.urls")),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(), name='password_reset_complete'),
]
