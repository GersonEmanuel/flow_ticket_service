from django.shortcuts import render

from accounts.models import Profile

# Create your views here.

def profile_detail(request, pk):
    profile = Profile.objects.get(pk=pk)
    return render(request, "accounts/profile_detail.html", {"profile": profile})