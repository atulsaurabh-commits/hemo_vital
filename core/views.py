from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import TemplateView, ListView, CreateView, FormView
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count
from datetime import timedelta
from django.http import JsonResponse

# Import all models and forms from THIS app
from .models import (
    CustomUser, UserProfile, HospitalProfile,
    Donation, Badge, UserBadge, Certificate,
    BloodRequest, BloodCamp, ContactMessage, Notification,
    BloodStock, GlobalSetting
)
from .forms import (
    UserRegistrationForm, HospitalRegistrationForm, CustomLoginForm,
    UserProfileUpdateForm, HospitalProfileUpdateForm, CustomPasswordChangeForm, NotificationSettingsForm,
    ContactForm, BloodRequestForm, BloodCampForm, DonationResponseForm
)
# Import the services file
from . import services

# ============================================================================ #
# 1. PERMISSION MIXINS
# ============================================================================ #

class DonorRequiredMixin(UserPassesTestMixin):
    """Verifies that the logged-in user has the 'DONOR' role."""
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.role == CustomUser.Role.DONOR

    def handle_no_permission(self):
        messages.error(self.request, "Access Denied: This page is for donors only.")
        return redirect('core:dashboard_redirect')

class HospitalRequiredMixin(UserPassesTestMixin):
    """Verifies that the logged-in user is a verified hospital admin."""
    def test_func(self):
        return (self.request.user.is_authenticated and 
                self.request.user.role == CustomUser.Role.HOSPITAL and
                hasattr(self.request.user, 'hospitalprofile') and
                self.request.user.hospitalprofile.is_verified)

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect('core:login')
        if (self.request.user.role == CustomUser.Role.HOSPITAL and 
            hasattr(self.request.user, 'hospitalprofile') and
            not self.request.user.hospitalprofile.is_verified):
            messages.warning(self.request, "Your account is pending verification by an administrator.")
        else:
            messages.error(self.request, "You do not have permission to access this page.")
        return redirect('core:home')

# ============================================================================ #
# 2. PUBLIC & CORE VIEWS
# ============================================================================ #
# ... (IndexView, AboutView, ContactView - No Changes) ...
class IndexView(TemplateView):
    template_name = 'core/home.html'

class AboutView(TemplateView):
    template_name = 'core/about.html'

class ContactView(FormView):
    template_name = 'core/contact.html'
    form_class = ContactForm
    success_url = reverse_lazy('core:contact')
    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Thank you for your message! We will get back to you shortly.")
        return super().form_valid(form)
# ============================================================================ #
# 3. AUTHENTICATION & REGISTRATION VIEWS
# ============================================================================ #
# ... (CustomLoginView, CustomLogoutView, RegistrationView, UserRegisterView, HospitalRegisterView - No Changes) ...
class CustomLoginView(LoginView):
    template_name = 'core/login.html'
    form_class = CustomLoginForm
    success_url = reverse_lazy('core:dashboard_redirect')

class CustomLogoutView(LogoutView):
    next_page = reverse_lazy('core:home')

class RegistrationView(View):
    template_name = 'core/register_simple.html'
    
    def get(self, request, *args, **kwargs):
        return render(request, self.template_name, {
            'user_form': UserRegistrationForm(),
            'hospital_form': HospitalRegistrationForm()
        })

class UserRegisterView(CreateView):
    model = CustomUser
    form_class = UserRegistrationForm
    template_name = 'core/register_simple.html' # Re-render this on error
    success_url = reverse_lazy('core:dashboard_redirect')
    
    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(self.request, f"Welcome, {user.username}! Your account has been created.")
        return redirect(self.get_success_url())

    def form_invalid(self, form):
        messages.error(self.request, "Please correct the errors below to register as a Hemo User.")
        return render(self.request, self.template_name, {
            'user_form': form, # Pass the invalid form back
            'hospital_form': HospitalRegistrationForm()
        })

class HospitalRegisterView(CreateView):
    model = CustomUser
    form_class = HospitalRegistrationForm
    template_name = 'core/register_simple.html' # Re-render this on error
    success_url = reverse_lazy('core:login')

    def form_valid(self, form):
        user = form.save()
        hospital_name = form.cleaned_data.get('hospital_name')
        messages.success(self.request, f"Thank you, {hospital_name}! Your registration is submitted for verification.")
        return redirect(self.get_success_url())

    def form_invalid(self, form):
        messages.error(self.request, "Please correct the errors below to register as a Hospital.")
        return render(self.request, self.template_name, {
            'user_form': UserRegistrationForm(),
            'hospital_form': form # Pass the invalid form back
        })
# ============================================================================ #
# 4. CENTRAL DASHBOARD REDIRECTOR
# ============================================================================ #
# ... (DashboardRedirectView - No Changes) ...
class DashboardRedirectView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        if request.user.role == CustomUser.Role.DONOR:
            return redirect('core:donor_dashboard')
        elif request.user.role == CustomUser.Role.HOSPITAL:
            return redirect('core:hospital_dashboard')
        elif request.user.is_staff:
            return redirect('core:home')
        return redirect('core:home')
# ============================================================================ #
# 5. DONOR-SPECIFIC VIEWS (NEW VIEW ADDED)
# ============================================================================ #

class DonorDashboardView(DonorRequiredMixin, TemplateView):
    template_name = 'core/donor_dashboard.html'
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        donations = Donation.objects.filter(donor=user).order_by('-donation_date')
        active_requests = BloodRequest.objects.filter(
            blood_group=user.userprofile.blood_group, is_active=True, expires_on__gt=timezone.now()
        ).order_by('urgency','-created_at')[:5]
        
        last_donation = donations.first()
        next_eligible_date = services.predict_next_eligible_date(user)
        
        context.update({
            'total_donations': donations.count(), 'last_donation': last_donation,
            'next_eligible_date': next_eligible_date, 'active_requests': active_requests,
            'response_form': DonationResponseForm() # Add the response form for the modal
        })
        return context

# ... (DonorProfileView, SettingsView, DonationHistoryView, LeaderboardView, NearbyRequestsView - No Changes) ...
class DonorProfileView(DonorRequiredMixin, View):
    template_name = 'core/donor_profile.html'
    def get(self, request, *args, **kwargs):
        form = UserProfileUpdateForm(instance=request.user.userprofile, initial={'first_name': request.user.first_name, 'last_name': request.user.last_name})
        return render(request, self.template_name, {'form': form})
    def post(self, request, *args, **kwargs):
        form = UserProfileUpdateForm(request.POST, request.FILES, instance=request.user.userprofile)
        if form.is_valid():
            form.save(); user = request.user; user.first_name = form.cleaned_data.get('first_name'); user.last_name = form.cleaned_data.get('last_name'); user.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('core:donor_profile')
        messages.error(request, 'Please correct the errors below.')
        return render(request, self.template_name, {'form': form})

class SettingsView(DonorRequiredMixin, View):
    template_name = 'core/settings.html'
    def get(self, request, *args, **kwargs):
        return render(request, self.template_name, {'password_form': CustomPasswordChangeForm(request.user),'notification_form': NotificationSettingsForm(instance=request.user.userprofile)})
    def post(self, request, *args, **kwargs):
        if 'change_password' in request.POST:
            form = CustomPasswordChangeForm(request.user, request.POST)
            if form.is_valid(): user = form.save(); update_session_auth_hash(request, user); messages.success(request, 'Password updated!'); return redirect('core:donor_settings')
        elif 'update_notifications' in request.POST:
            form = NotificationSettingsForm(request.POST, instance=request.user.userprofile)
            if form.is_valid(): form.save(); messages.success(request, 'Notifications updated.'); return redirect('core:donor_settings')
        context = {'password_form': CustomPasswordChangeForm(request.user),'notification_form': NotificationSettingsForm(instance=request.user.userprofile)}
        if 'change_password' in request.POST: context['password_form'] = form
        elif 'update_notifications' in request.POST: context['notification_form'] = form
        messages.error(request, 'Please correct the error(s) below.')
        return render(request, self.template_name, context)

class DonationHistoryView(DonorRequiredMixin, ListView):
    model = Donation
    template_name = 'core/donation_history.html'
    context_object_name = 'donations'
    paginate_by = 10
    def get_queryset(self): return Donation.objects.filter(donor=self.request.user).order_by('-donation_date')

class LeaderboardView(DonorRequiredMixin, ListView):
    model = CustomUser
    template_name = 'core/leaderboard.html'
    context_object_name = 'top_donors'
    paginate_by = 15
    def get_queryset(self):
        return CustomUser.objects.filter(role=CustomUser.Role.DONOR, donations__status='Completed').annotate(donation_count=Count('donations')).filter(donation_count__gt=0).order_by('-donation_count')
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs); user_rank = "N/A"
        try: all_donors_ranked = list(self.get_queryset().values_list('id', flat=True)); user_rank = all_donors_ranked.index(self.request.user.id) + 1
        except ValueError: pass
        context['user_rank'] = user_rank
        return context

class NearbyRequestsView(DonorRequiredMixin, ListView):
    model = BloodRequest
    template_name = 'core/nearby_requests.html'
    context_object_name = 'requests'
    paginate_by = 5
    def get_queryset(self):
        user_profile = self.request.user.userprofile
        return BloodRequest.objects.filter(is_active=True, blood_group=user_profile.blood_group, expires_on__gt=timezone.now()).order_by('urgency', '-created_at')

# views.py
from django.views import View
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from .forms import DonationResponseForm
from .models import BloodRequest, Donation, Notification
from django.contrib.auth.mixins import LoginRequiredMixin

class RespondToRequestView(DonorRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        form = DonationResponseForm(request.POST)
        request_id = request.POST.get('request_id')
        blood_request = get_object_or_404(BloodRequest, id=request_id)
        donor = request.user

        if form.is_valid():
            # Check duplicate response
            existing = Donation.objects.filter(
                donor=donor,
                hospital_name=blood_request.hospital.hospitalprofile.hospital_name,
                status=Donation.DonationStatus.PENDING
            ).first()

            if existing:
                return JsonResponse({'status':'error', 'message':'You already responded.'}, status=400)

            # Create pending donation
            donation = Donation.objects.create(
                donor=donor,
                hospital_name=blood_request.hospital.hospitalprofile.hospital_name,
                location=blood_request.hospital.hospitalprofile.city,
                donation_date=timezone.now().date(),
                units=blood_request.units_required,
                status=Donation.DonationStatus.PENDING
            )

            # Optional: send notification to hospital
            Notification.objects.create(
                recipient=blood_request.hospital,
                message=f"Donor {donor.first_name} {donor.last_name} responded to {blood_request.blood_group} request.",
                notification_type=Notification.NotificationType.REQUEST_UPDATE
            )

            return JsonResponse({'status':'success', 'message':'Response sent!'})
        else:
            return JsonResponse({'status':'error','errors':form.errors.as_json()}, status=400)


# ============================================================================ #
# 6. HOSPITAL-SPECIFIC VIEWS
# ============================================================================ #
# ... (HospitalDashboardView, BloodRequestCreateView, etc. - No Changes) ...
class HospitalDashboardView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        if request.user.role != CustomUser.Role.HOSPITAL:
            return redirect('core:dashboard_redirect')

        # Blood requests for this hospital
        recent_active_requests = BloodRequest.objects.filter(
            hospital=request.user,
            is_active=True
        ).order_by('-created_at')[:5]

        # Stats
        total_requests = BloodRequest.objects.filter(hospital=request.user).count()
        active_requests_count = BloodRequest.objects.filter(hospital=request.user, is_active=True).count()
        completed_requests_count = Donation.objects.filter(
        hospital_name=request.user.hospitalprofile.hospital_name,status=Donation.DonationStatus.CONFIRMED).count()

        # Pending donations from donors
        pending_donations = Donation.objects.filter(
            hospital_name=request.user.hospitalprofile.hospital_name,
            status=Donation.DonationStatus.PENDING
        )

        context = {
            'recent_active_requests': recent_active_requests,
            'total_requests': total_requests,
            'active_requests_count': active_requests_count,
            'completed_requests_count': completed_requests_count,
            'pending_donations': pending_donations,
        }
        return render(request, 'core/hospital_dashboard.html', context)

class BloodRequestCreateView(HospitalRequiredMixin, CreateView):
    model = BloodRequest
    form_class = BloodRequestForm
    template_name = 'core/create_request.html'
    success_url = reverse_lazy('core:hospital_dashboard')
    def form_valid(self, form):
        form.instance.hospital = self.request.user
        blood_request = form.save()
        messages.success(self.request, "Blood request created successfully.")
        matching_donors = services.find_matching_donors(blood_request)
        notification_message = (f"New {blood_request.urgency} request for {blood_request.blood_group} blood at {blood_request.hospital.hospitalprofile.hospital_name}.")
        notifications_to_create = [Notification(recipient=donor, message=notification_message, notification_type=Notification.NotificationType.BLOOD_REQUEST) for donor in matching_donors]
        if notifications_to_create:
            Notification.objects.bulk_create(notifications_to_create)
            messages.info(self.request, f"Notified {len(notifications_to_create)} matching donors.")
        else: messages.warning(self.request, "No matching donors found in your area.")
        return redirect(self.get_success_url())

class BloodCampCreateView(HospitalRequiredMixin, CreateView):
    model = BloodCamp
    form_class = BloodCampForm
    template_name = 'core/create_camp.html'
    success_url = reverse_lazy('core:hospital_dashboard')
    def form_valid(self, form):
        form.instance.organized_by = self.request.user; messages.success(self.request, "Blood camp scheduled successfully."); return super().form_valid(form)

class HospitalProfileView(HospitalRequiredMixin, View):
    template_name = 'core/hospital_profile.html'
    def get(self, request, *args, **kwargs):
        user = request.user; initial_data = {'first_name': user.first_name, 'last_name': user.last_name}
        profile_form = HospitalProfileUpdateForm(instance=user.hospitalprofile, initial=initial_data)
        context = {'page_title': "Manage Hospital Profile", 'form': profile_form}
        return render(request, self.template_name, context)
    def post(self, request, *args, **kwargs):
        user = request.user
        form = HospitalProfileUpdateForm(request.POST, request.FILES, instance=user.hospitalprofile)
        if form.is_valid():
            form.save(); user.first_name = form.cleaned_data.get('first_name'); user.last_name = form.cleaned_data.get('last_name'); user.save()
            messages.success(request, 'Your hospital profile has been updated successfully!')
            return redirect('core:hospital_profile')
        else:
            messages.error(request, 'Please correct the errors below.')
            context = {'page_title': "Manage Hospital Profile", 'form': form}
            return render(request, self.template_name, context)

class ManageRequestsView(HospitalRequiredMixin, ListView):
    model = BloodRequest
    template_name = 'core/hospital_manage_request.html'
    context_object_name = 'requests'
    paginate_by = 10
    def get_queryset(self): return BloodRequest.objects.filter(hospital=self.request.user).order_by('-created_at')
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs); context['page_title'] = "Manage All Blood Requests"; return context

class BloodStockView(HospitalRequiredMixin, View):
    template_name = 'core/blood_stock.html'
    def get(self, request, *args, **kwargs):
        hospital = request.user; blood_groups = UserProfile.BloodGroup.choices; stock_data = {}
        for blood_group_id, blood_group_label in blood_groups:
            stock_obj, created = BloodStock.objects.get_or_create(hospital=hospital, blood_group=blood_group_id)
            stock_data[blood_group_id] = stock_obj.units
        context = {'page_title': "Manage Blood Stock", 'stock_data': stock_data,}
        return render(request, self.template_name, context)
    def post(self, request, *args, **kwargs):
        hospital = request.user; blood_groups = UserProfile.BloodGroup.choices
        try:
            for blood_group_id, _ in blood_groups:
                units = request.POST.get(blood_group_id)
                if units is not None and units.isdigit():
                    BloodStock.objects.update_or_create(hospital=hospital, blood_group=blood_group_id, defaults={'units': int(units)})
            messages.success(request, "Blood stock has been updated successfully!")
        except Exception as e:
            messages.error(request, f"An error occurred: {e}")
        return redirect('core:blood_stock')

def confirm_donation(request, donation_id):
    if not request.user.is_authenticated or request.user.role != CustomUser.Role.HOSPITAL:
        messages.error(request, "You are not authorized.")
        return redirect('core:dashboard_redirect')

    donation = get_object_or_404(Donation, id=donation_id)
    
    if donation.status == Donation.DonationStatus.PENDING:
        donation.status = Donation.DonationStatus.CONFIRMED
        donation.save()
        messages.success(request, f"Donation from {donation.donor.get_full_name()} confirmed!")
    
    return redirect('core:hospital_dashboard')

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Donation

class UpdateDonationStatusView(LoginRequiredMixin, View):
    """
    Allows hospital to confirm or reject a donor's donation response.
    AJAX POST request expected with 'action' field: 'confirm' or 'reject'
    """
    def post(self, request, donation_id, *args, **kwargs):
        # Ensure only hospitals can perform this action
        if request.user.role != CustomUser.Role.HOSPITAL:
            return JsonResponse({'status': 'error', 'message': 'Unauthorized'}, status=403)

        donation = get_object_or_404(Donation, id=donation_id)

        action = request.POST.get('action')
        if action == 'confirm':
            donation.status = Donation.DonationStatus.CONFIRMED
            donation.save()
            message = f"Donation by {donation.donor.get_full_name()} confirmed."
        elif action == 'reject':
            donation.status = Donation.DonationStatus.REJECTED
            donation.save()
            message = f"Donation by {donation.donor.get_full_name()} rejected."
        else:
            return JsonResponse({'status': 'error', 'message': 'Invalid action'}, status=400)

        return JsonResponse({'status': 'success', 'message': message})
    

# core/views.py
import openai
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
import json

# Load your OpenAI API key
openai.api_key = settings.OPENAI_API_KEY

@csrf_exempt
def chatbot_message(request):
    """
    Receives message from frontend, sends to OpenAI GPT-3.5, and returns response
    """
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            user_message = data.get("message", "").strip()
            if not user_message:
                return JsonResponse({"error": "Empty message"}, status=400)

            # Call OpenAI Chat API
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": user_message}],
                temperature=0.7,
                max_tokens=300
            )

            answer = response.choices[0].message.content
            return JsonResponse({"answer": answer})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)
    return JsonResponse({"error": "Invalid request method"}, status=405)
