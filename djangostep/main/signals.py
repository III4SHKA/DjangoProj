from io import BytesIO
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.db.models import F
from django.core.files.base import ContentFile
from reportlab.pdfgen import canvas
from .models import Profile, Ticket

User = get_user_model()


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


def _display_name(user) -> str:
    try:
        p = getattr(user, "profile", None)
        if p and p.full_name:
            return p.full_name
    except Exception:
        pass
    return user.get_username() or (user.email or f"user#{user.id}")


def _build_ticket_pdf(ticket: Ticket) -> bytes:
    buf = BytesIO()
    c = canvas.Canvas(buf)
    c.setTitle(f"Ticket #{ticket.id}")

    c.drawString(50, 800, "E-Ticket")
    c.drawString(50, 780, f"Event ID: {ticket.event.id}")
    c.drawString(50, 760, f"Name: {_display_name(ticket.user)}")
    c.drawString(50, 740, f"Date: {ticket.event.date.strftime('%Y-%m-%d %H:%M')}")
    c.drawString(50, 720, f"Location: {ticket.event.location}")

    c.showPage()
    c.save()
    return buf.getvalue()


@receiver(post_save, sender=Ticket)
def on_ticket_created(sender, instance: Ticket, created, **kwargs):
    if not created:
        return


    type(instance.event).objects.filter(pk=instance.event_id).update(
        seats_taken=F("seats_taken") + 1
    )

    if not instance.pdf_file:
        pdf_bytes = _build_ticket_pdf(instance)
        filename = f"ticket_event{instance.event_id}_user{instance.user_id}_{instance.id}.pdf"
        instance.pdf_file.save(filename, ContentFile(pdf_bytes), save=True)


@receiver(post_delete, sender=Ticket)
def on_ticket_deleted(sender, instance: Ticket, **kwargs):
    type(instance.event).objects.filter(pk=instance.event_id, seats_taken__gt=0).update(
        seats_taken=F("seats_taken") - 1
    )
