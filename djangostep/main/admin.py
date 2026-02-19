from django.contrib import admin
from .models import Event, Profile, Ticket


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "date", "location", "seats_total", "seats_taken", "organizer", "is_registration_open")
    list_filter = ("date", "location", "is_registration_open")
    search_fields = ("title", "description", "location")


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "full_name", "manager_requested", "manager_approved")
    list_filter = ("manager_requested", "manager_approved")
    search_fields = ("user__username", "user__email", "full_name")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("user", "event", "created_at", "pdf_file")
    search_fields = ("user__username", "event__title")
