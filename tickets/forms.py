# forms.py
from django import forms
from .models import Ticket

class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = [
            'ticket_number',
            'name', 
            'location',
            'contact',
            'event_name',
            'event_description',
            'event_date',
            'event_month',
            'event_year',
            'is_checked',
            'is_active'
        ]
        widgets = {
            'ticket_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter ticket number'
            }),
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter full name'
            }),
            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter location'
            }),
            'contact': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter contact number'
            }),
            'event_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter event name'
            }),
            'event_description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter event description',
                'rows': 3
            }),
            'event_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'event_month': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 12,
                'placeholder': '1-12'
            }),
            'event_year': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 2020,
                'max': 2030,
                'placeholder': 'e.g., 2024'
            }),
            'is_checked': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'ticket_number': 'Ticket Number',
            'name': 'Full Name',
            'location': 'Location',
            'contact': 'Contact Number',
            'event_name': 'Event Name',
            'event_description': 'Event Description',
            'event_date': 'Event Date',
            'event_month': 'Event Month',
            'event_year': 'Event Year',
            'is_checked': 'Checked In?',
            'is_active': 'Active Ticket?'
        }

    def clean_ticket_number(self):
        ticket_number = self.cleaned_data.get('ticket_number')
        # Check for uniqueness if creating new instance
        if not self.instance.pk:  # New ticket being created
            if Ticket.objects.filter(ticket_number=ticket_number).exists():
                raise forms.ValidationError("A ticket with this number already exists.")
        return ticket_number

    def clean_event_month(self):
        event_month = self.cleaned_data.get('event_month')
        if event_month < 1 or event_month > 12:
            raise forms.ValidationError("Month must be between 1 and 12.")
        return event_month

    def clean_event_year(self):
        event_year = self.cleaned_data.get('event_year')
        if event_year < 2020 or event_year > 2030:
            raise forms.ValidationError("Year must be between 2020 and 2030.")
        return event_year  # FIXED: Added the missing return statement


class ImportTicketsForm(forms.Form):
    file = forms.FileField(
        label='Select File',
        help_text='Supported formats: CSV, Excel (.xlsx, .xls)',
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.csv,.xlsx,.xls'
        })
    )
    
    IMPORT_CHOICES = [
        ('csv', 'CSV File'),
        ('excel', 'Excel File'),
    ]
    
    file_type = forms.ChoiceField(
        choices=IMPORT_CHOICES,
        initial='csv',
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    
    # Optional: Add mapping fields for CSV
    has_headers = forms.BooleanField(
        initial=True,
        required=False,
        label='File has headers',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )


class CSVColumnMappingForm(forms.Form):
    # These fields will help map CSV columns to model fields
    ticket_number = forms.ChoiceField(choices=[], label='Ticket Number Column')
    name = forms.ChoiceField(choices=[], label='Name Column')
    contact = forms.ChoiceField(choices=[], label='Contact Column')
    location = forms.ChoiceField(choices=[], label='Location Column')
    event_name = forms.ChoiceField(choices=[], label='Event Name Column')
    event_description = forms.ChoiceField(choices=[], label='Event Description Column', required=False)
    event_date = forms.ChoiceField(choices=[], label='Event Date Column')
    event_month = forms.ChoiceField(choices=[], label='Event Month Column')
    event_year = forms.ChoiceField(choices=[], label='Event Year Column')