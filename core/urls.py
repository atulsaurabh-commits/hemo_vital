from django.urls import path
from django.urls import path
from . import views
from django.conf import settings
from .views import RespondToRequestView  # import the view class
from .views import UpdateDonationStatusView
from .views import chatbot_message

from django.conf.urls.static import static
from .views import (
    # 1. Public & Core Views
    IndexView,
    AboutView,
    ContactView,

    # 2. Authentication & Registration Views
    CustomLoginView,
    CustomLogoutView,
    RegistrationView,
    UserRegisterView,
    HospitalRegisterView,

    # 3. Central Dashboard Redirector
    DashboardRedirectView,

    # 4. Donor-Specific Views
    DonorDashboardView,
    DonorProfileView,
    SettingsView,
    DonationHistoryView,
    LeaderboardView,
    NearbyRequestsView,

    # 5. Hospital-Specific Views
    HospitalDashboardView,
    BloodRequestCreateView,
    ManageRequestsView,
    BloodStockView,
    HospitalProfileView,
)

app_name = 'core'

urlpatterns = [
    # ==========================================
    # 1. Public & Core URLs
    # ==========================================
    path('', IndexView.as_view(), name='home'),
    path('about/', AboutView.as_view(), name='about'),
    path('contact/', ContactView.as_view(), name='contact'),

    # ==========================================
    # 2. Authentication & Registration URLs
    # ==========================================
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', CustomLogoutView.as_view(), name='logout'),
    path('register/', RegistrationView.as_view(), name='register'),
    path('register/user/', UserRegisterView.as_view(), name='user_register'),
    path('register/hospital/', HospitalRegisterView.as_view(), name='hospital_register'),
    
    # ==========================================
    # 3. Central Dashboard Redirector
    # ==========================================
    path('dashboard/', DashboardRedirectView.as_view(), name='dashboard_redirect'),
    
    # ==========================================
    # 4. Donor-Specific URLs
    # ==========================================
    path('donor/dashboard/', DonorDashboardView.as_view(), name='donor_dashboard'),
    path('donor/profile/', DonorProfileView.as_view(), name='donor_profile'),
    path('donor/settings/', SettingsView.as_view(), name='donor_settings'),
    path('donor/history/', DonationHistoryView.as_view(), name='donation_history'),
    path('donor/leaderboard/', LeaderboardView.as_view(), name='leaderboard'),
    path('donor/requests/', NearbyRequestsView.as_view(), name='nearby_requests'),
    path('respond/', RespondToRequestView.as_view(), name='respond_to_request'),

    # ==========================================
    # 5. Hospital-Specific URLs
    # ==========================================
    path('hospital/dashboard/', HospitalDashboardView.as_view(), name='hospital_dashboard'),
    path('hospital/request/create/', BloodRequestCreateView.as_view(), name='create_request'),
    path('hospital/request/manage/', ManageRequestsView.as_view(), name='manage_request'),
    path('hospital/stock/', BloodStockView.as_view(), name='blood_stock'),
    path('hospital/profile/', HospitalProfileView.as_view(), name='hospital_profile'),
    path('hospital/donation/<int:donation_id>/update/',UpdateDonationStatusView.as_view(),name='update_donation_status'),
   

    path("chatbot/message/", chatbot_message, name="chatbot_message"),




] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)