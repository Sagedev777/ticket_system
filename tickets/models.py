# models.py
from django.db import models

class Ticket(models.Model):
    ticket_number = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=150)
    location = models.CharField(max_length=150)
    contact = models.CharField(max_length=20)

    # Google Money Platform Uganda — recurring events (month-to‑month, year‑to‑year)
    event_name = models.CharField(max_length=200)
    event_description = models.TextField(blank=True, null=True)

    event_date = models.DateField()            # full specific date
    event_month = models.IntegerField()        # for filtering
    event_year = models.IntegerField()         # for filtering

    # Status fields
    is_checked = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)  # ticket validity flag

    # System metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Ticket"
        verbose_name_plural = "Tickets"

    def __str__(self):
        return f"{self.ticket_number} - {self.name}"

