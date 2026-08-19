from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path, include

from tracking.views import DashboardView, DatabaseOverviewView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('tracking.urls')),

    # Semaine 2 : dashboard + authentification dédiée (page HTML, distincte
    # de /admin/, pensée pour l'administrateur "métier" du produit).
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path('dashboard/', DashboardView.as_view(), name='dashboard'),
    path('database/', DatabaseOverviewView.as_view(), name='database'),
    path('', DashboardView.as_view(), name='home'),
]
