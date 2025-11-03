from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    CustomUser, UserProfile, HospitalProfile,
    Donation, Badge, UserBadge, Certificate,
    BloodRequest, BloodCamp, BloodStock,
    Notification, AIPredictionLog, ContactMessage, GlobalSetting
)

# ============================================================================ #
# 1. ACTIONS
# ============================================================================ #

@admin.action(description='Mark selected hospitals as verified')
def make_verified(modeladmin, request, queryset):
    """Admin action to mark one or more hospitals as verified."""
    queryset.update(is_verified=True)

# ============================================================================ #
# 2. AUTHENTICATION & PROFILE ADMINS
# ============================================================================ #

class CustomUserAdmin(UserAdmin):
    """Custom admin for the CustomUser model."""
    model = CustomUser
    list_display = ('email', 'username', 'role', 'hemo_id', 'is_staff', 'is_active')
    list_filter = ('role', 'is_staff', 'is_active')
    search_fields = ('email', 'username', 'hemo_id') # Required for autocomplete
    ordering = ('email',)
    fieldsets = UserAdmin.fieldsets + (
        ('Custom Info', {'fields': ('role', 'hemo_id')}),
    )
    readonly_fields = ('hemo_id', 'last_login', 'date_joined')

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'gender', 'blood_group', 'contact_number', 'city', 'state')
    search_fields = ('user__email', 'user__username', 'contact_number')
    list_filter = ('gender', 'blood_group', 'state')

@admin.register(HospitalProfile)
class HospitalProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'hospital_name', 'hospital_reg_id', 'city', 'is_verified')
    search_fields = ('hospital_name', 'hospital_reg_id', 'user__email')
    list_filter = ('is_verified', 'state')
    actions = [make_verified]
    readonly_fields = ('user',)

# ============================================================================ #
# 3. DONOR-RELATED ADMINS
# ============================================================================ #

@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = ('donor', 'hospital_name', 'donation_date', 'status')
    list_filter = ('status', 'donation_date')
    autocomplete_fields = ('donor',)
    search_fields = ('donor__username', 'hospital_name') # Required for autocomplete

@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    list_display = ('name', 'required_donations')
    search_fields = ('name',) # Required for autocomplete

@admin.register(UserBadge)
class UserBadgeAdmin(admin.ModelAdmin):
    list_display = ('user', 'badge', 'date_awarded')
    autocomplete_fields = ('user', 'badge')

@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ('certificate_id', 'donation')
    search_fields = ('certificate_id',)
    autocomplete_fields = ('donation',)

# ============================================================================ #
# 4. HOSPITAL-RELATED ADMINS
# ============================================================================ #

@admin.register(BloodRequest)
class BloodRequestAdmin(admin.ModelAdmin):
    list_display = ('hospital', 'patient_name', 'blood_group', 'urgency', 'is_active')
    list_filter = ('urgency', 'is_active', 'blood_group')
    autocomplete_fields = ('hospital',)
    search_fields = ('patient_name', 'hospital__hospitalprofile__hospital_name')

@admin.register(BloodCamp)
class BloodCampAdmin(admin.ModelAdmin):
    list_display = ('title', 'organized_by', 'venue', 'start_datetime', 'is_active')
    list_filter = ('is_active',)
    autocomplete_fields = ('organized_by',)
    search_fields = ('title', 'venue')

@admin.register(BloodStock)
class BloodStockAdmin(admin.ModelAdmin):
    list_display = ('hospital', 'blood_group', 'units', 'last_updated')
    list_filter = ('blood_group',)
    search_fields = ('hospital__hospitalprofile__hospital_name',)
    autocomplete_fields = ('hospital',)

# ============================================================================ #
# 5. NOTIFICATION & AI ADMINS
# ============================================================================ #

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'notification_type', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read')
    search_fields = ('recipient__username', 'message')
    readonly_fields = ('created_at',)

@admin.register(AIPredictionLog)
class AIPredictionLogAdmin(admin.ModelAdmin):
    list_display = ('prediction_type', 'target_user', 'timestamp')
    list_filter = ('prediction_type',)
    readonly_fields = ('prediction_type', 'target_user', 'input_data', 'output_data', 'timestamp')

# ============================================================================ #
# 6. OTHER CORE & GLOBAL ADMINS
# ============================================================================ #

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject', 'submitted_at', 'is_resolved')
    list_filter = ('is_resolved',)
    readonly_fields = ('name', 'email', 'subject', 'message', 'submitted_at')

@admin.register(GlobalSetting)
class GlobalSettingAdmin(admin.ModelAdmin):
    def has_add_permission(self, request): return False
    def has_delete_permission(self, request, obj=None): return False

# ============================================================================ #
# REGISTRATION
# ============================================================================ #

# Register the CustomUser model with its custom admin class
admin.site.register(CustomUser, CustomUserAdmin)

