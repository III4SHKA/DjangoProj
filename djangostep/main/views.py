from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction, IntegrityError
from django.db.models import Count
from django.contrib.auth.models import Group
from django.http import HttpResponseForbidden

from .models import Event, Ticket, Profile
from .forms import RegisterForm, EventForm


def is_super(u):
    return u.is_authenticated and u.is_superuser


def is_manager(u):
    return u.is_authenticated and (u.is_superuser or u.groups.filter(name="Manager").exists())


def _can_manage_event(user, event: Event) -> bool:
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return user.groups.filter(name="Manager").exists() and event.organizer_id == user.id


def index(request):
    events = Event.objects.all().order_by("date")

    date_filter = request.GET.get("date", "").strip()
    location_filter = request.GET.get("location", "").strip()

    if date_filter:
        events = events.filter(date__date=date_filter)
    if location_filter:
        events = events.filter(location__icontains=location_filter)

    can_add_event = is_manager(request.user)

    return render(request, "main/index.html", {
        "events": events,
        "can_add_event": can_add_event,
        "date_filter": date_filter,
        "location_filter": location_filter,
    })


def event_detail(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    ticket = None
    if request.user.is_authenticated:
        ticket = Ticket.objects.filter(user=request.user, event=event).first()

    return render(request, "main/event_detail.html", {
        "event": event,
        "ticket": ticket,
        "can_manage_event": _can_manage_event(request.user, event),
    })


def register(request):
    if request.user.is_authenticated:
        return redirect("index")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            if user.is_superuser:
                return redirect("manager_requests")
            return redirect("index")
    else:
        form = RegisterForm()

    return render(request, "main/register.html", {"form": form})


class UserLoginView(LoginView):
    template_name = "main/login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        user = self.request.user
        if user.is_superuser:
            return reverse("manager_requests")
        return self.get_redirect_url() or reverse("index")


def logout_view(request):
    auth_logout(request)
    return redirect("index")


@login_required
@transaction.atomic
def book_ticket(request, event_id):
    if request.method != "POST":
        return redirect("event_detail", event_id=event_id)

    event = Event.objects.select_for_update().get(id=event_id)

    if not event.is_registration_open:
        return redirect("event_detail", event_id=event_id)

    if event.seats_taken >= event.seats_total:
        return redirect("event_detail", event_id=event_id)

    try:
        Ticket.objects.create(user=request.user, event=event)
    except IntegrityError:
        return redirect("event_detail", event_id=event_id)

    return redirect("my_events")


@login_required
def my_events(request):
    tickets = Ticket.objects.filter(user=request.user).select_related("event").order_by("event__date")
    return render(request, "main/my_events.html", {"tickets": tickets})


@login_required
@transaction.atomic
def remove_ticket(request, event_id):
    if request.method != "POST":
        return redirect("my_events")

    event = Event.objects.select_for_update().get(id=event_id)
    ticket = Ticket.objects.filter(user=request.user, event=event).first()
    if ticket:
        ticket.delete()

    return redirect("my_events")


@user_passes_test(is_super)
def manager_requests(request):
    pending = Profile.objects.filter(manager_requested=True, manager_approved=False)\
        .select_related("user").order_by("user__date_joined")
    return render(request, "main/manager_requests.html", {"pending": pending})


@user_passes_test(is_super)
def approve_manager(request, profile_id):
    if request.method != "POST":
        return redirect("manager_requests")

    profile = get_object_or_404(Profile, id=profile_id)
    manager_group, _ = Group.objects.get_or_create(name="Manager")

    profile.manager_approved = True
    profile.manager_requested = True
    profile.save()

    u = profile.user
    u.groups.add(manager_group)
    u.is_staff = True 
    u.save()

    return redirect("manager_requests")


@user_passes_test(is_super)
def reject_manager(request, profile_id):
    if request.method != "POST":
        return redirect("manager_requests")

    profile = get_object_or_404(Profile, id=profile_id)
    profile.manager_requested = False
    profile.manager_approved = False
    profile.save()

    manager_group = Group.objects.filter(name="Manager").first()
    u = profile.user
    if manager_group:
        u.groups.remove(manager_group)
    u.is_staff = False
    u.save()

    return redirect("manager_requests")


@user_passes_test(is_super)
def delete_event(request, event_id):
    if request.method == "POST":
        event = get_object_or_404(Event, id=event_id)
        event.delete()
    return redirect("index")


@login_required
@user_passes_test(is_manager)
def add_event(request):
    if request.method == "POST":
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save(commit=False)
            event.organizer = request.user
            event.save()
            return redirect("index")
    else:
        form = EventForm()

    return render(request, "main/add_event.html", {"form": form})


@login_required
@user_passes_test(is_manager)
def edit_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if not _can_manage_event(request.user, event):
        return HttpResponseForbidden("Ти не можеш редагувати чужий івент.")

    if request.method == "POST":
        form = EventForm(request.POST, request.FILES, instance=event)
        if form.is_valid():
            form.save()
            return redirect("event_detail", event_id=event.id)
    else:
        form = EventForm(instance=event)

    return render(request, "main/edit_event.html", {"form": form, "event": event})


@login_required
@user_passes_test(is_manager)
def close_registration(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if not _can_manage_event(request.user, event):
        return HttpResponseForbidden("Ти не можеш закривати реєстрацію чужого івенту.")

    if request.method == "POST":
        event.is_registration_open = False
        event.save(update_fields=["is_registration_open"])

    return redirect("event_detail", event_id=event.id)


@login_required
@user_passes_test(is_manager)
def participants(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if not _can_manage_event(request.user, event):
        return HttpResponseForbidden("Ти не можеш дивитись учасників чужого івенту.")

    tickets = Ticket.objects.filter(event=event).select_related("user").order_by("created_at")
    return render(request, "main/participants.html", {"event": event, "tickets": tickets})


@user_passes_test(is_super)
def organizer_stats(request):
    rows = (Event.objects
            .values("organizer__username")
            .annotate(events_count=Count("id"))
            .order_by("-events_count", "organizer__username"))
    return render(request, "main/organizer_stats.html", {"rows": rows})
