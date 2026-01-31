from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('signup/', views.signup, name='signup'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('guest-login/', views.guest_login, name='guest_login'),
    path('upload/', views.upload_photos, name='upload_photos'),
    path('arrange/', views.arrange_sequence, name='arrange_sequence'),
    path('generate-pdf/', views.generate_pdf, name='generate_pdf'),
]