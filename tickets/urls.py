from django.urls import path

app_name = "tickets"

urlpatterns = [

    path("", views.tickets_list, name="list")
    
]
