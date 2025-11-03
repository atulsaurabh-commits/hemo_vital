from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordChangeForm
from django import forms
from .models import (
    CustomUser, UserProfile, HospitalProfile, ContactMessage,
    BloodRequest, BloodCamp, Donation
)

# ============================================================================ #
# 1. AUTHENTICATION & REGISTRATION FORMS
# ============================================================================ #

class UserRegistrationForm(UserCreationForm):
    """Form for Hemo User (Donor) registration."""
    gender = forms.ChoiceField(choices=UserProfile.Gender.choices)
    date_of_birth = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    weight = forms.IntegerField(label="Weight (in Kgs)")
    blood_group = forms.ChoiceField(choices=UserProfile.BloodGroup.choices)
    contact_number = forms.CharField(max_length=15)
    address = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}))
    city = forms.CharField(max_length=100)
    state = forms.CharField(max_length=100)
    pincode = forms.CharField(max_length=6)
    profile_photo = forms.ImageField(required=False)

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('first_name', 'last_name', 'username', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = CustomUser.Role.DONOR
        if commit:
            user.save()
            # Manually create the profile, as signals are removed
            UserProfile.objects.create(
                user=user,
                gender=self.cleaned_data.get('gender'),
                date_of_birth=self.cleaned_data.get('date_of_birth'),
                weight=self.cleaned_data.get('weight'),
                blood_group=self.cleaned_data.get('blood_group'),
                contact_number=self.cleaned_data.get('contact_number'),
                address=self.cleaned_data.get('address'),
                city=self.cleaned_data.get('city'),
                state=self.cleaned_data.get('state'),
                pincode=self.cleaned_data.get('pincode'),
                profile_photo=self.cleaned_data.get('profile_photo')
            )
        return user

class HospitalRegistrationForm(UserCreationForm):
    """Form for Hemo Hospital Admin registration."""
    admin_full_name = forms.CharField(label="Your Full Name", max_length=255)
    admin_gender = forms.ChoiceField(label="Your Gender", choices=UserProfile.Gender.choices)
    admin_dob = forms.DateField(label="Your Date of Birth", widget=forms.DateInput(attrs={'type': 'date'}))
    admin_designation = forms.CharField(label="Your Designation", max_length=100)
    hospital_name = forms.CharField(max_length=255)
    hospital_reg_id = forms.CharField(max_length=100)
    hospital_logo = forms.ImageField(required=False)
    address = forms.CharField(label="Hospital Address", widget=forms.Textarea(attrs={'rows': 2}))
    city = forms.CharField(max_length=100)
    state = forms.CharField(max_length=100)
    pincode = forms.CharField(max_length=6)
    contact_number = forms.CharField(label="Hospital Contact Number", max_length=15)
    website = forms.URLField(required=False)

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('username', 'email') # User's first/last name will be admin's full name

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = CustomUser.Role.HOSPITAL
        
        full_name_parts = self.cleaned_data.get('admin_full_name', '').split()
        user.first_name = full_name_parts[0] if full_name_parts else ''
        user.last_name = ' '.join(full_name_parts[1:]) if len(full_name_parts) > 1 else ''
        
        if commit:
            user.save()
            # Manually create the profile, as signals are removed
            HospitalProfile.objects.create(
                user=user,
                admin_full_name=self.cleaned_data.get('admin_full_name'),
                admin_gender=self.cleaned_data.get('admin_gender'),
                admin_dob=self.cleaned_data.get('admin_dob'),
                admin_designation=self.cleaned_data.get('admin_designation'),
                hospital_name=self.cleaned_data.get('hospital_name'),
                hospital_reg_id=self.cleaned_data.get('hospital_reg_id'),
                address=self.cleaned_data.get('address'),
                city=self.cleaned_data.get('city'),
                state=self.cleaned_data.get('state'),
                pincode=self.cleaned_data.get('pincode'),
                contact_number=self.cleaned_data.get('contact_number'),
                website=self.cleaned_data.get('website'),
                hospital_logo=self.cleaned_data.get('hospital_logo')
            )
        return user

class CustomLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs) # Modern, error-free super() call
        self.fields['username'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Enter your email...'})
        self.fields['password'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Enter your password...'})

# ============================================================================ #
# 2. PROFILE & SETTINGS FORMS
# ============================================================================ #

class UserProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(required=True)
    last_name = forms.CharField(required=True)
    class Meta:
        model = UserProfile
        exclude = ['user']

class HospitalProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(label="Admin First Name", max_length=150, required=True)
    last_name = forms.CharField(label="Admin Last Name", max_length=150, required=True)
    class Meta:
        model = HospitalProfile
        exclude = ['user', 'is_verified']

class CustomPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

class NotificationSettingsForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['email_notifications_enabled', 'sms_notifications_enabled']

# ============================================================================ #
# 3. DONOR-SPECIFIC FORMS
# ============================================================================ #

class DonationResponseForm(forms.Form):
    age = forms.IntegerField(label="Current Age", required=True, min_value=18)
    weight = forms.IntegerField(label="Current Weight (in Kgs)", required=True, min_value=50)
    has_disease = forms.BooleanField(label="I confirm I am NOT suffering from any chronic diseases.", required=True)

# ============================================================================ #
# 4. HOSPITAL-SPECIFIC FORMS
# ============================================================================ #

class DateTimeInput(forms.DateTimeInput):
    input_type = 'datetime-local'

class BloodRequestForm(forms.ModelForm):
    class Meta:
        model = BloodRequest
        exclude = ['hospital', 'is_active', 'created_at']
        widgets = {
            'expires_on': DateTimeInput(),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

class BloodCampForm(forms.ModelForm):
    class Meta:
        model = BloodCamp
        exclude = ['organized_by', 'is_active']
        widgets = {
            'start_datetime': DateTimeInput(),
            'end_datetime': DateTimeInput(),
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

# ============================================================================ #
# 5. CORE PUBLIC FORMS
# ============================================================================ #

class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'subject', 'message']

