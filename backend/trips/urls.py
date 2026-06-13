from django.urls import path

from .views import TripDetailView, TripPlanView

urlpatterns = [
    path("trips/plan/", TripPlanView.as_view(), name="trip-plan"),
    path("trips/<uuid:trip_id>/", TripDetailView.as_view(), name="trip-detail"),
]
