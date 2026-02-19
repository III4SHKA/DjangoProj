from django.db import models
from django.conf import settings


class Event(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    date = models.DateTimeField()
    location = models.CharField(max_length=255)

    seats_total = models.PositiveIntegerField()
    seats_taken = models.PositiveIntegerField(default=0)

    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="events",
    )

    image = models.ImageField(upload_to="events/", blank=True, null=True)

    image_url = models.URLField(max_length=500, blank=True, null=True)

    is_registration_open = models.BooleanField(default=True)

    def __str__(self):
        return self.title

    @property
    def seats_free(self):
        return max(self.seats_total - self.seats_taken, 0)


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )

    full_name = models.CharField(max_length=255, blank=True)

    manager_requested = models.BooleanField(default=False)
    manager_approved = models.BooleanField(default=False)

    def __str__(self):
        return f"Profile: {self.user}"


class Ticket(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tickets")
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="tickets")
    created_at = models.DateTimeField(auto_now_add=True)

    # PDF квиток
    pdf_file = models.FileField(upload_to="tickets/", blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "event"], name="unique_ticket_user_event")
        ]

    def __str__(self):
        return f"{self.user} -> {self.event}"
