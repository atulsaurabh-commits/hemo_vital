from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.db.models.signals import post_save
from django.dispatch import receiver
import uuid

# ============================================================================ #
# 1. AUTHENTICATION & PROFILE MODELS
# ============================================================================ #

class CustomUserManager(BaseUserManager):
    def create_user(self, email, password, **extra_fields):
        if not email: raise ValueError(_('The Email must be set'))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', CustomUser.Role.ADMIN)
        if not extra_fields.get('is_staff'): raise ValueError(_('Superuser must have is_staff=True.'))
        if not extra_fields.get('is_superuser'): raise ValueError(_('Superuser must have is_superuser=True.'))
        return self.create_user(email, password, **extra_fields)

class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"; DONOR = "DONOR", "Donor"; HOSPITAL = "HOSPITAL", "Hospital"
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(_('email address'), unique=True)
    role = models.CharField(max_length=50, choices=Role.choices, default=Role.DONOR)
    hemo_id = models.CharField(max_length=20, unique=True, blank=True, null=True, editable=False)
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']
    objects = CustomUserManager()

    def save(self, *args, **kwargs):
        if not self.hemo_id:
            prefix = "HV-HOS-" if self.role == self.Role.HOSPITAL else "HV-USR-"
            self.hemo_id = prefix + str(uuid.uuid4().hex)[:6].upper()
        super().save(*args, **kwargs)
    def __str__(self): return f"{self.email} ({self.get_role_display()})"

class UserProfile(models.Model):
    class BloodGroup(models.TextChoices):
        A_POSITIVE = 'A+', 'A+'; A_NEGATIVE = 'A-', 'A-'; B_POSITIVE = 'B+', 'B+'; B_NEGATIVE = 'B-', 'B-';
        O_POSITIVE = 'O+', 'O+'; O_NEGATIVE = 'O-', 'O-'; AB_POSITIVE = 'AB+', 'AB+'; AB_NEGATIVE = 'AB-', 'AB-'
    class Gender(models.TextChoices):
        MALE = 'Male', 'Male'; FEMALE = 'Female', 'Female'; OTHER = 'Other', 'Other'
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, primary_key=True, related_name='userprofile')
    gender = models.CharField(max_length=10, choices=Gender.choices, null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    weight = models.PositiveIntegerField(null=True, blank=True, help_text="Weight in Kgs")
    blood_group = models.CharField(max_length=3, choices=BloodGroup.choices, null=True, blank=True)
    contact_number = models.CharField(max_length=15, null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    city = models.CharField(max_length=100, null=True, blank=True)
    state = models.CharField(max_length=100, null=True, blank=True)
    pincode = models.CharField(max_length=6, null=True, blank=True)
    profile_photo = models.ImageField(upload_to='profile_photos/', default='profile_photos/default.png')
    last_donation_date = models.DateField(null=True, blank=True)
    is_available = models.BooleanField(default=True)
    email_notifications_enabled = models.BooleanField(default=True)
    sms_notifications_enabled = models.BooleanField(default=False)
    
    def __str__(self): return f"Profile: {self.user.email}"

class HospitalProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, primary_key=True, related_name='hospitalprofile')
    admin_full_name = models.CharField(max_length=255)
    admin_gender = models.CharField(max_length=10, choices=UserProfile.Gender.choices)
    admin_dob = models.DateField()
    admin_designation = models.CharField(max_length=100)
    hospital_name = models.CharField(max_length=255)
    hospital_reg_id = models.CharField(max_length=100, unique=True)
    hospital_logo = models.ImageField(upload_to='hospital_logos/', default='hospital_logos/default.png')
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=6)
    contact_number = models.CharField(max_length=15)
    website = models.URLField(blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    def __str__(self): return f"Hospital: {self.hospital_name}"

# ============================================================================ #
# 2. DONOR-RELATED MODELS
# ============================================================================ #

class Donation(models.Model):
    class DonationStatus(models.TextChoices):
        PENDING = 'Pending'
        CONFIRMED = 'Confirmed'
        REJECTED = 'Rejected'

    donor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='donations')
    hospital_name = models.CharField(max_length=255)
    location = models.CharField(max_length=100)
    donation_date = models.DateField()
    units = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=10, choices=DonationStatus.choices, default=DonationStatus.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.donor.username} - {self.status}"


class Badge(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    icon_class = models.CharField(max_length=50)
    required_donations = models.PositiveIntegerField(default=1)
    def __str__(self): return self.name

class UserBadge(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='user_badges')
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE)
    date_awarded = models.DateTimeField(auto_now_add=True)
    class Meta: unique_together = ('user', 'badge')
    def __str__(self): return f"{self.user.username} - {self.badge.name}"

class Certificate(models.Model):
    donation = models.OneToOneField(Donation, on_delete=models.CASCADE, related_name='certificate')
    certificate_id = models.CharField(max_length=50, unique=True)
    generated_on = models.DateTimeField(auto_now_add=True)
    file_path = models.FileField(upload_to='certificates/')
    def __str__(self): return f"Certificate for {self.donation}"

# ============================================================================ #
# 3. HOSPITAL-RELATED MODELS
# ============================================================================ #

class BloodRequest(models.Model):
    class UrgencyLevel(models.TextChoices):
        CRITICAL = 'Critical'
        URGENT = 'Urgent'
        NORMAL = 'Normal'

    hospital = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='blood_requests')
    patient_name = models.CharField(max_length=150)
    patient_age = models.PositiveIntegerField()
    blood_group = models.CharField(max_length=3, choices=UserProfile.BloodGroup.choices)
    units_required = models.PositiveIntegerField(default=1)
    urgency = models.CharField(max_length=20, choices=UrgencyLevel.choices, default=UrgencyLevel.NORMAL)
    family_member_name = models.CharField(max_length=150)
    contact_number = models.CharField(max_length=15)
    address = models.TextField()
    notes = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    expires_on = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    # New fields for response tracking
    donor = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='donor_responses')
    status = models.CharField(max_length=20, choices=[('Pending','Pending'),('Accepted','Accepted')], default='Pending')

    def __str__(self):
        return f"{self.blood_group} request by {self.hospital.hospitalprofile.hospital_name}"

    is_active = models.BooleanField(default=True)

    def check_fulfillment(self):
        """
        Automatically deactivate request if total confirmed donations >= units_required
        """
        total_confirmed_units = Donation.objects.filter(
            hospital_name=self.hospital.hospitalprofile.hospital_name,
            status=Donation.DonationStatus.CONFIRMED
        ).aggregate(total=models.Sum('units'))['total'] or 0

        if total_confirmed_units >= self.units_required:
            self.is_active = False
            self.save()

class BloodCamp(models.Model):
    organized_by = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='camps')
    title = models.CharField(max_length=200)
    venue = models.TextField()
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    def __str__(self): return self.title

# --- THIS CLASS WAS MISSING ---
class BloodStock(models.Model):
    """
    Model to track the units of each blood group available at a hospital.
    """
    hospital = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='blood_stock')
    blood_group = models.CharField(max_length=3, choices=UserProfile.BloodGroup.choices)
    units = models.PositiveIntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        # Ensures that a hospital can only have one entry per blood group
        unique_together = ('hospital', 'blood_group')

    def __str__(self):
        return f"{self.hospital.hospitalprofile.hospital_name} - {self.blood_group}: {self.units} units"
# --- END OF MISSING CLASS ---


# ============================================================================ #
# 4. NOTIFICATION & AI MODELS
# ============================================================================ #

class Notification(models.Model):
    class NotificationType(models.TextChoices):
        BLOOD_REQUEST = 'BLOOD_REQUEST', 'New Blood Request'
        REQUEST_UPDATE = 'REQUEST_UPDATE', 'Request Status Update'
        BADGE_UNLOCKED = 'BADGE_UNLOCKED', 'Badge Unlocked'
        CAMP_ALERT = 'CAMP_ALERT', 'New Blood Camp'
        SYSTEM_ALERT = 'SYSTEM_ALERT', 'System Alert'
    recipient = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    notification_type = models.CharField(max_length=50, choices=NotificationType.choices)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ['-created_at']
    def __str__(self): return f"Notification for {self.recipient.username}"

class AIPredictionLog(models.Model):
    class PredictionType(models.TextChoices):
        DONOR_MATCH = 'DONOR_MATCH', 'Donor Matching'
        ELIGIBILITY_PREDICTION = 'ELIGIBILITY_PREDICTION', 'Eligibility Prediction'
    prediction_type = models.CharField(max_length=50, choices=PredictionType.choices)
    target_user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True)
    input_data = models.JSONField(null=True)
    output_data = models.JSONField(null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f"{self.get_prediction_type_display()}"

# ============================================================================ #
# 5. OTHER CORE MODELS
# ============================================================================ #

class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    submitted_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False)
    def __str__(self): return f"Message from {self.name}"

# ============================================================================ #
# 6. HEMOVITAL (Global Settings)
# ============================================================================ #

class GlobalSetting(models.Model):
    donation_gap_days = models.PositiveIntegerField(default=90)
    default_search_radius_km = models.PositiveIntegerField(default=10)
    site_contact_email = models.EmailField(default="support@hemovital.com")
    def __str__(self): return "HemoVital Global Settings"
    def save(self, *args, **kwargs): self.pk = 1; super(GlobalSetting, self).save(*args, **kwargs)
    @classmethod
    def load(cls): return cls.objects.get_or_create(pk=1)[0]

