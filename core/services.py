from datetime import timedelta
from django.utils import timezone
from django.db.models import Q

# Import all necessary models from the core app
from .models import CustomUser, BloodRequest

# ============================================================================ #
# 1. AI-POWERED DONOR MATCHING SERVICE
# ============================================================================ #

def find_matching_donors(blood_request):
    """
    Finds and returns a queryset of eligible donors for a given blood request.

    This is the core of the smart matching feature. It filters donors based on:
    1. Blood Group Compatibility (Basic for now).
    2. Availability Toggle (is_available=True).
    3. Location (simple city/state match).
    4. Eligibility (last donation date is more than 90 days ago).
    """
    
    #Implement more complex blood group compatibility logic (e.g., O- can donate to all).
    required_blood_group = blood_request.blood_group
    
    # Get the hospital's location from the request itself
    request_city = blood_request.hospital.hospitalprofile.city
    request_state = blood_request.hospital.hospitalprofile.state

    # Define the eligibility date (90 days ago)
    eligibility_date = timezone.now().date() - timedelta(days=90)

    # Query for all users who meet all criteria using Q objects for complex lookups
    matching_donors_qs = CustomUser.objects.filter(
        role=CustomUser.Role.DONOR,
        userprofile__is_available=True,
        userprofile__blood_group=required_blood_group,
        userprofile__city__iexact=request_city, # Case-insensitive city match
        userprofile__state__iexact=request_state, # Case-insensitive state match
    ).filter(
        # Q object to find donors who have either:
        # 1. Never donated (last_donation_date is NULL) OR
        # 2. Their last donation was on or before the eligibility_date
        Q(userprofile__last_donation_date__isnull=True) | 
        Q(userprofile__last_donation_date__lte=eligibility_date)
    )
    
    # This is a good place to log the prediction event if needed in the future
    
    return matching_donors_qs


# ============================================================================ #
# 2. ELIGIBILITY PREDICTION SERVICE
# ============================================================================ #

def predict_next_eligible_date(donor):
    """
    Calculates and returns the next eligible donation date for a donor.
    Returns a specific string if they are currently eligible.
    """
    if not isinstance(donor, CustomUser) or not hasattr(donor, 'userprofile'):
        return None

    last_donation_date = donor.userprofile.last_donation_date
    
    if last_donation_date:
        # Assuming the donation gap is 90 days
        eligible_date = last_donation_date + timedelta(days=90)
        
        # If the eligible date has already passed, they are ready now
        if timezone.now().date() >= eligible_date:
            return "Ready to Donate!"
        else:
            return eligible_date
    else:
        # If they have never donated, they are always ready
        return "Ready to Donate!"

