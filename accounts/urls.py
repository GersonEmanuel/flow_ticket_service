from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("/<int:pk>/", views.profile_detail, name="profile_detail"),
]
