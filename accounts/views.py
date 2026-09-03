from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import Profile
from .forms import ProfileForm

# Create your views here.

@login_required
def profile_detail(request, pk):
    profile = get_object_or_404(Profile, pk=pk)
    return render(request, "accounts/profile_detail.html", {"profile": profile})

@login_required
def my_profile(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    return redirect("accounts:profile_detail", pk=profile.pk)

@login_required
def edit_profile(request, pk):
    profile = get_object_or_404(Profile, pk=pk)
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=profile)
        if form.is_valid():
            profile = form.save()
            return redirect(profile.get_absolute_url())
    else:
        form = ProfileForm(instance=profile)

    return render(request, "accounts/edit_profile.html", {"profile": profile, "form": form})
        