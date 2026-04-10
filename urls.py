from django.contrib import admin
from django.urls import path, include
from supplier_purchase.views import dashboard
from pharmacy.views import user_login, user_logout
from django.contrib.auth import views as auth_views
from django.shortcuts import redirect
def home_redirect(request):
    return redirect('login')
urlpatterns = [
    path('', home_redirect, name='home'),

    # ADMIN ✅ (you missed this)
    path('admin/', admin.site.urls),

    # HOME ✅ (fixes Not Found: /)
    path('', dashboard, name='home'),   # OR redirect to dashboard (see note below)

    # AUTH
    path('login/', user_login, name='login'),
    path('logout/', user_logout, name='logout'),
    path('accounts/', include('django.contrib.auth.urls')),

    # DASHBOARD
    path('dashboard/', dashboard, name='dashboard'),

    # APP URLS
    path('pharmacy/', include('pharmacy.urls')),
    path('supplier/', include('supplier_purchase.urls')),

    # PASSWORD RESET
    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='pharmacy/password_reset.html'
        ),
        name='password_reset'
    ),
    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='pharmacy/password_reset_done.html'
        ),
        name='password_reset_done'
    ),

    path("billing/", include("billing.urls")),

]











     
     
     
     
     
      
