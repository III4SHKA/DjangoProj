from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("event/<int:event_id>/", views.event_detail, name="event_detail"),

    path("event/add/", views.add_event, name="add_event"),
    path("event/<int:event_id>/edit/", views.edit_event, name="edit_event"),
    path("event/<int:event_id>/delete/", views.delete_event, name="delete_event"),

    path("event/<int:event_id>/close/", views.close_registration, name="close_registration"),
    path("event/<int:event_id>/participants/", views.participants, name="participants"),
    path("stats/organizers/", views.organizer_stats, name="organizer_stats"),

    path("register/", views.register, name="register"),
    path("login/", views.UserLoginView.as_view(), name="login"),
    path("logout/", views.logout_view, name="logout"),

    path("event/<int:event_id>/book/", views.book_ticket, name="book_ticket"),
    path("my-events/", views.my_events, name="my_events"),
    path("event/<int:event_id>/remove/", views.remove_ticket, name="remove_ticket"),

    path("manager-requests/", views.manager_requests, name="manager_requests"),
    path("manager-requests/<int:profile_id>/approve/", views.approve_manager, name="approve_manager"),
    path("manager-requests/<int:profile_id>/reject/", views.reject_manager, name="reject_manager"),
]
