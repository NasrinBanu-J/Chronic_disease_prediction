from django.urls import path
from .views import test_api
from . import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register, name='register'),
    path('forgot/', views.forgot_password, name='forgot_password'),
    path('profile/', views.profile, name='profile'),
    path('upload/', views.upload, name='upload'),
    path('report/', views.report, name='report'),
    path('api/test/', views.test_api, name='test_api'),
    path('reset-password/<uidb64>/<token>/', views.reset_password, name='reset_password'),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)