import io
import pandas as pd
import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Ticket
from django.utils import timezone
from .forms import TicketForm
from django.http import HttpResponse
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from datetime import datetime
from django.db import transaction
from .forms import ImportTicketsForm, CSVColumnMappingForm 
from django.db.models import Count


@login_required
def ticket_list(request):
    query = request.GET.get("q")
    status_filter = request.GET.get("status")
    tickets = Ticket.objects.all()

    # Search functionality
    if query:
        tickets = tickets.filter(
            Q(ticket_number__icontains=query) |
            Q(name__icontains=query) |
            Q(contact__icontains=query) |
            Q(location__icontains=query) |
            Q(event_name__icontains=query)
        )
        messages.info(request, f"Found {tickets.count()} tickets matching '{query}'")

    # Status filtering
    if status_filter:
        if status_filter == 'checked':
            tickets = tickets.filter(is_checked=True)
        elif status_filter == 'unchecked':
            tickets = tickets.filter(is_checked=False)
        elif status_filter == 'active':
            tickets = tickets.filter(is_active=True)
        elif status_filter == 'inactive':
            tickets = tickets.filter(is_active=False)

    # Pagination
    paginator = Paginator(tickets, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'tickets': page_obj,
        'query': query,
        'status_filter': status_filter,
        'total_tickets': tickets.count(),
    }
    return render(request, "tickets/list.html", context)

@login_required
def ticket_create(request):
    if request.method == "POST":
        form = TicketForm(request.POST)
        if form.is_valid():
            ticket = form.save()
            messages.success(request, f'Ticket "{ticket.ticket_number}" created successfully!')
            return redirect("tickets:ticket_list")  # FIXED: Added namespace
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = TicketForm()
    
    context = {
        'form': form,
        'title': 'Create New Ticket'
    }
    return render(request, "tickets/form.html", context)

@login_required
def ticket_edit(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    
    if request.method == "POST":
        form = TicketForm(request.POST, instance=ticket)
        if form.is_valid():
            ticket = form.save()
            messages.success(request, f'Ticket "{ticket.ticket_number}" updated successfully!')
            return redirect("tickets:ticket_list")  # FIXED: Added namespace
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = TicketForm(instance=ticket)
    
    context = {
        'form': form,
        'title': f'Edit Ticket: {ticket.ticket_number}',
        'ticket': ticket
    }
    return render(request, "tickets/form.html", context)

@login_required
def ticket_delete(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    
    if request.method == "POST":
        ticket_number = ticket.ticket_number
        ticket.delete()
        messages.success(request, f'Ticket "{ticket_number}" deleted successfully!')
        return redirect("tickets:ticket_list")  # FIXED: Added namespace
    
    # GET request - show confirmation page
    context = {
        'ticket': ticket
    }
    return render(request, "tickets/confirm_delete.html", context)

@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    context = {
        'ticket': ticket
    }
    return render(request, "tickets/detail.html", context)

@login_required
def toggle_check_status(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    
    if request.method == "POST":
        ticket.is_checked = not ticket.is_checked
        ticket.save()
        
        status = "checked in" if ticket.is_checked else "checked out"
        messages.success(request, f'Ticket "{ticket.ticket_number}" has been {status}!')
        
        return redirect("tickets:ticket_list")  # FIXED: Added namespace
    
    return redirect("tickets:ticket_detail", pk=pk)  # FIXED: Added namespace

@login_required
def toggle_active_status(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    
    if request.method == "POST":
        ticket.is_active = not ticket.is_active
        ticket.save()
        
        status = "activated" if ticket.is_active else "deactivated"
        messages.success(request, f'Ticket "{ticket.ticket_number}" has been {status}!')
        
        return redirect("tickets:ticket_list")  # FIXED: Added namespace
    
    return redirect("tickets:ticket_detail", pk=pk)  # FIXED: Added namespace

@login_required
def bulk_check_in(request):
    if request.method == "POST":
        ticket_numbers = request.POST.get('ticket_numbers', '').strip()
        if not ticket_numbers:
            messages.error(request, 'Please enter at least one ticket number.')
            return redirect('tickets:ticket_list')  # FIXED: Added namespace
        
        # Split by comma or newline and clean up
        numbers = [num.strip() for num in ticket_numbers.replace('\n', ',').split(',') if num.strip()]
        
        updated_count = 0
        not_found = []
        
        for number in numbers:
            try:
                ticket = Ticket.objects.get(ticket_number=number)
                if not ticket.is_checked:
                    ticket.is_checked = True
                    ticket.save()
                    updated_count += 1
            except Ticket.DoesNotExist:
                not_found.append(number)
        
        if updated_count > 0:
            messages.success(request, f'Successfully checked in {updated_count} ticket(s)!')
        
        if not_found:
            messages.warning(request, f'Ticket numbers not found: {", ".join(not_found)}')
        
        return redirect('tickets:ticket_list')  # FIXED: Added namespace
    
    return redirect('tickets:ticket_list')  # FIXED: Added namespace

@login_required
def print_ticket(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    context = {
        'ticket': ticket
    }
    return render(request, "tickets/print_ticket.html", context)



@login_required
def print_ticket_list(request):
    # Get filter parameters from request
    query = request.GET.get("q", "")
    status_filter = request.GET.get("status", "")
    
    # Filter tickets based on parameters
    tickets = Ticket.objects.all()
    
    if query:
        tickets = tickets.filter(
            Q(ticket_number__icontains=query) |
            Q(name__icontains=query) |
            Q(contact__icontains=query) |
            Q(location__icontains=query) |
            Q(event_name__icontains=query)
        )
    
    if status_filter:
        if status_filter == 'checked':
            tickets = tickets.filter(is_checked=True)
        elif status_filter == 'unchecked':
            tickets = tickets.filter(is_checked=False)
        elif status_filter == 'active':
            tickets = tickets.filter(is_active=True)
        elif status_filter == 'inactive':
            tickets = tickets.filter(is_active=False)
    
    # Create PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=0.5*inch, bottomMargin=0.5*inch)
    
    # Create styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        spaceAfter=30,
        textColor=colors.HexColor('#4285F4'),
        alignment=1  # Center aligned
    )
    
    # Create content
    content = []
    
    # Title
    title_text = "Google Money Platform UG - Ticket List"
    if query:
        title_text += f" - Search: '{query}'"
    if status_filter:
        status_display = dict(
            checked='Checked In',
            unchecked='Not Checked', 
            active='Active',
            inactive='Inactive'
        ).get(status_filter, '')
        title_text += f" - Status: {status_display}"
    
    content.append(Paragraph(title_text, title_style))
    content.append(Spacer(1, 0.2*inch))
    
    # Summary
    summary_text = f"Total Tickets: {tickets.count()} | Generated on: {timezone.now().strftime('%Y-%m-%d %H:%M')}"
    content.append(Paragraph(summary_text, styles['Normal']))
    content.append(Spacer(1, 0.3*inch))
    
    # Create table data
    table_data = [['Ticket No.', 'Name', 'Contact', 'Location', 'Event', 'Event Date', 'Status']]
    
    for ticket in tickets:
        status = []
        if ticket.is_checked:
            status.append("Checked")
        else:
            status.append("Pending")
        if not ticket.is_active:
            status.append("Inactive")
        
        table_data.append([
            ticket.ticket_number,
            ticket.name,
            ticket.contact,
            ticket.location,
            ticket.event_name[:30] + '...' if len(ticket.event_name) > 30 else ticket.event_name,
            ticket.event_date.strftime('%Y-%m-%d'),
            ', '.join(status)
        ])
    
    # Create table
    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4285F4')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
    ]))
    
    content.append(table)
    
    # Build PDF
    doc.build(content)
    
    # Prepare response
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="ticket_list_{timezone.now().strftime("%Y%m%d_%H%M")}.pdf"'
    
    return response


@login_required
def print_ticket_list_advanced(request):
    # Get parameters
    query = request.GET.get("q", "")
    status_filter = request.GET.get("status", "")
    export_type = request.GET.get("type", "list")  # list or detailed
    
    # Filter tickets
    tickets = Ticket.objects.all()
    
    if query:
        tickets = tickets.filter(
            Q(ticket_number__icontains=query) |
            Q(name__icontains=query) |
            Q(contact__icontains=query) |
            Q(location__icontains=query) |
            Q(event_name__icontains=query)
        )
    
    if status_filter:
        if status_filter == 'checked':
            tickets = tickets.filter(is_checked=True)
        elif status_filter == 'unchecked':
            tickets = tickets.filter(is_checked=False)
        elif status_filter == 'active':
            tickets = tickets.filter(is_active=True)
        elif status_filter == 'inactive':
            tickets = tickets.filter(is_active=False)
    
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=0.5*inch, bottomMargin=0.5*inch)
    styles = getSampleStyleSheet()
    
    content = []
    
    # Header
    header_style = ParagraphStyle(
        'Header',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#4285F4'),
        alignment=1,
        spaceAfter=20
    )
    
    content.append(Paragraph("GOOGLE MONEY PLATFORM UGANDA", header_style))
    content.append(Paragraph("TICKET MANAGEMENT SYSTEM", styles['Heading2']))
    content.append(Spacer(1, 0.2*inch))
    
    # Filters info
    filters_text = f"Report Date: {timezone.now().strftime('%Y-%m-%d %H:%M')} | Total Tickets: {tickets.count()}"
    if query:
        filters_text += f" | Search: '{query}'"
    if status_filter:
        status_display = {
            'checked': 'Checked In',
            'unchecked': 'Pending Check-in', 
            'active': 'Active',
            'inactive': 'Inactive'
        }.get(status_filter, 'All')
        filters_text += f" | Status: {status_display}"
    
    content.append(Paragraph(filters_text, styles['Normal']))
    content.append(Spacer(1, 0.3*inch))
    
    if export_type == "detailed":
        # Detailed export - one ticket per section
        for ticket in tickets:
            # Ticket header
            ticket_header = f"Ticket: {ticket.ticket_number}"
            content.append(Paragraph(ticket_header, styles['Heading2']))
            
            # Ticket details in a table
            ticket_data = [
                ['Field', 'Value'],
                ['Full Name', ticket.name],
                ['Contact', ticket.contact],
                ['Location', ticket.location],
                ['Event Name', ticket.event_name],
                ['Event Date', ticket.event_date.strftime('%Y-%m-%d')],
                ['Event Description', ticket.event_description or 'N/A'],
                ['Status', 'Checked In' if ticket.is_checked else 'Pending Check-in'],
                ['Active', 'Yes' if ticket.is_active else 'No'],
                ['Created', ticket.created_at.strftime('%Y-%m-%d %H:%M')]
            ]
            
            ticket_table = Table(ticket_data, colWidths=[2*inch, 4*inch])
            ticket_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4285F4')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            
            content.append(ticket_table)
            content.append(Spacer(1, 0.3*inch))
            
    else:
        # List export - table format
        table_data = [['Ticket No.', 'Name', 'Contact', 'Event', 'Date', 'Status']]
        
        for ticket in tickets:
            status_parts = []
            if ticket.is_checked:
                status_parts.append("✓")
            else:
                status_parts.append("⏳")
            if not ticket.is_active:
                status_parts.append("❌")
            
            table_data.append([
                ticket.ticket_number,
                ticket.name,
                ticket.contact,
                ticket.event_name[:25] + '...' if len(ticket.event_name) > 25 else ticket.event_name,
                ticket.event_date.strftime('%m/%d/%Y'),
                ' '.join(status_parts)
            ])
        
        table = Table(table_data, repeatRows=1, colWidths=[1.2*inch, 1.5*inch, 1.2*inch, 2*inch, 0.8*inch, 0.6*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4285F4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        
        content.append(table)
    
    # Footer
    content.append(Spacer(1, 0.5*inch))
    footer_text = f"Generated by Google Money Platform UG Ticket System | Page"
    content.append(Paragraph(footer_text, styles['Normal']))
    
    doc.build(content)
    
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    filename = f"tickets_{timezone.now().strftime('%Y%m%d_%H%M')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response



@login_required
def import_tickets(request):
    if request.method == 'POST':
        form = ImportTicketsForm(request.POST, request.FILES)
        if form.is_valid():
            file = request.FILES['file']
            file_type = form.cleaned_data['file_type']
            has_headers = form.cleaned_data['has_headers']
            
            try:
                if file_type == 'csv':
                    result = import_from_csv(file, has_headers)
                else:  # excel
                    result = import_from_excel(file)
                
                if result['success']:
                    messages.success(request, 
                        f"Successfully imported {result['imported']} tickets. "
                        f"{result['skipped']} tickets were skipped."
                    )
                    if result['errors']:
                        for error in result['errors'][:5]:  # Show first 5 errors
                            messages.warning(request, error)
                else:
                    messages.error(request, result['error'])
                    
                return redirect('tickets:ticket_list')
                
            except Exception as e:
                messages.error(request, f"Error importing file: {str(e)}")
    else:
        form = ImportTicketsForm()
    
    context = {
        'form': form,
        'title': 'Import Tickets'
    }
    return render(request, 'tickets/import.html', context)

def import_from_csv(file, has_headers=True):
    """Import tickets from CSV file"""
    try:
        # Read the CSV file
        file_content = file.read().decode('utf-8')
        csv_data = csv.reader(io.StringIO(file_content))
        rows = list(csv_data)
        
        if has_headers and rows:
            headers = rows[0]
            data_rows = rows[1:]
        else:
            headers = [f'col_{i}' for i in range(len(rows[0]))]
            data_rows = rows
        
        imported = 0
        skipped = 0
        errors = []
        
        with transaction.atomic():
            for i, row in enumerate(data_rows, start=2 if has_headers else 1):
                if len(row) < 5:  # Minimum required fields
                    skipped += 1
                    errors.append(f"Row {i}: Insufficient data")
                    continue
                
                try:
                    # Map columns - adjust indices based on your CSV structure
                    # This is a basic mapping, you might want to make it configurable
                    ticket_data = {
                        'ticket_number': row[0].strip(),
                        'name': row[1].strip(),
                        'contact': row[2].strip(),
                        'location': row[3].strip(),
                        'event_name': row[4].strip(),
                        'event_description': row[5].strip() if len(row) > 5 else '',
                    }
                    
                    # Parse date fields
                    if len(row) > 6 and row[6]:
                        try:
                            event_date = datetime.strptime(row[6].strip(), '%Y-%m-%d').date()
                            ticket_data['event_date'] = event_date
                            ticket_data['event_month'] = event_date.month
                            ticket_data['event_year'] = event_date.year
                        except ValueError:
                            # Try other date formats if needed
                            try:
                                event_date = datetime.strptime(row[6].strip(), '%d/%m/%Y').date()
                                ticket_data['event_date'] = event_date
                                ticket_data['event_month'] = event_date.month
                                ticket_data['event_year'] = event_date.year
                            except ValueError:
                                ticket_data['event_date'] = timezone.now().date()
                                ticket_data['event_month'] = timezone.now().month
                                ticket_data['event_year'] = timezone.now().year
                    else:
                        ticket_data['event_date'] = timezone.now().date()
                        ticket_data['event_month'] = timezone.now().month
                        ticket_data['event_year'] = timezone.now().year
                    
                    # Check if ticket number already exists
                    if Ticket.objects.filter(ticket_number=ticket_data['ticket_number']).exists():
                        skipped += 1
                        errors.append(f"Row {i}: Ticket number {ticket_data['ticket_number']} already exists")
                        continue
                    
                    # Create ticket
                    Ticket.objects.create(**ticket_data)
                    imported += 1
                    
                except Exception as e:
                    skipped += 1
                    errors.append(f"Row {i}: {str(e)}")
                    continue
        
        return {
            'success': True,
            'imported': imported,
            'skipped': skipped,
            'errors': errors
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': f"Error reading CSV file: {str(e)}"
        }

def import_from_excel(file):
    """Import tickets from Excel file"""
    try:
        # Read Excel file
        df = pd.read_excel(file)
        
        imported = 0
        skipped = 0
        errors = []
        
        with transaction.atomic():
            for index, row in df.iterrows():
                try:
                    # Map columns - adjust based on your Excel structure
                    ticket_data = {
                        'ticket_number': str(row.get('ticket_number', row.get('Ticket Number', ''))).strip(),
                        'name': str(row.get('name', row.get('Name', ''))).strip(),
                        'contact': str(row.get('contact', row.get('Contact', ''))).strip(),
                        'location': str(row.get('location', row.get('Location', ''))).strip(),
                        'event_name': str(row.get('event_name', row.get('Event Name', ''))).strip(),
                        'event_description': str(row.get('event_description', row.get('Event Description', ''))).strip(),
                    }
                    
                    # Skip if required fields are empty
                    if not all([ticket_data['ticket_number'], ticket_data['name'], ticket_data['contact']]):
                        skipped += 1
                        errors.append(f"Row {index + 2}: Missing required fields")
                        continue
                    
                    # Parse date
                    event_date = None
                    date_columns = ['event_date', 'Event Date', 'date', 'Date']
                    for col in date_columns:
                        if col in row and pd.notna(row[col]):
                            try:
                                if isinstance(row[col], str):
                                    event_date = datetime.strptime(row[col].strip(), '%Y-%m-%d').date()
                                else:
                                    event_date = row[col].date()
                                break
                            except (ValueError, AttributeError):
                                continue
                    
                    if event_date:
                        ticket_data['event_date'] = event_date
                        ticket_data['event_month'] = event_date.month
                        ticket_data['event_year'] = event_date.year
                    else:
                        ticket_data['event_date'] = timezone.now().date()
                        ticket_data['event_month'] = timezone.now().month
                        ticket_data['event_year'] = timezone.now().year
                    
                    # Parse month and year if provided separately
                    if 'event_month' in row and pd.notna(row['event_month']):
                        try:
                            ticket_data['event_month'] = int(row['event_month'])
                        except (ValueError, TypeError):
                            pass
                    
                    if 'event_year' in row and pd.notna(row['event_year']):
                        try:
                            ticket_data['event_year'] = int(row['event_year'])
                        except (ValueError, TypeError):
                            pass
                    
                    # Check for duplicate ticket number
                    if Ticket.objects.filter(ticket_number=ticket_data['ticket_number']).exists():
                        skipped += 1
                        errors.append(f"Row {index + 2}: Ticket number {ticket_data['ticket_number']} already exists")
                        continue
                    
                    # Create ticket
                    Ticket.objects.create(**ticket_data)
                    imported += 1
                    
                except Exception as e:
                    skipped += 1
                    errors.append(f"Row {index + 2}: {str(e)}")
                    continue
        
        return {
            'success': True,
            'imported': imported,
            'skipped': skipped,
            'errors': errors
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': f"Error reading Excel file: {str(e)}"
        }

@login_required
def download_template(request, file_type):
    """Download import template file"""
    if file_type == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="ticket_import_template.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'ticket_number', 'name', 'contact', 'location', 
            'event_name', 'event_description', 'event_date'
        ])
        writer.writerow([
            'TICKET001', 'John Doe', '0755123456', 'Kampala', 
            'Google Money Event', 'Monthly money platform event', '2024-12-25'
        ])
        
    elif file_type == 'excel':
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="ticket_import_template.xlsx"'
        
        df = pd.DataFrame({
            'ticket_number': ['TICKET001'],
            'name': ['John Doe'],
            'contact': ['0755123456'],
            'location': ['Kampala'],
            'event_name': ['Google Money Event'],
            'event_description': ['Monthly money platform event'],
            'event_date': ['2024-12-25'],
            'event_month': [12],
            'event_year': [2024]
        })
        
        with pd.ExcelWriter(response, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Tickets', index=False)
    
    return response


@login_required
def dashboard(request):
    """Main dashboard with statistics"""
    # Get basic counts
    total_tickets = Ticket.objects.count()
    checked_in_tickets = Ticket.objects.filter(is_checked=True).count()
    not_checked_tickets = Ticket.objects.filter(is_checked=False).count()
    active_tickets = Ticket.objects.filter(is_active=True).count()
    inactive_tickets = Ticket.objects.filter(is_active=False).count()
    
    # Get monthly statistics
    current_year = timezone.now().year
    monthly_stats = Ticket.objects.filter(
        event_year=current_year
    ).values('event_month').annotate(
        total=Count('id'),
        checked=Count('id', filter=Q(is_checked=True)),
        not_checked=Count('id', filter=Q(is_checked=False))
    ).order_by('event_month')
    
    # Get event statistics
    event_stats = Ticket.objects.values('event_name').annotate(
        total=Count('id'),
        checked=Count('id', filter=Q(is_checked=True)),
        not_checked=Count('id', filter=Q(is_checked=False))
    ).order_by('-total')[:10]  # Top 10 events
    
    # Recent activity
    recent_tickets = Ticket.objects.all().order_by('-created_at')[:5]
    recent_checkins = Ticket.objects.filter(is_checked=True).order_by('-updated_at')[:5]
    
    context = {
        'total_tickets': total_tickets,
        'checked_in_tickets': checked_in_tickets,
        'not_checked_tickets': not_checked_tickets,
        'active_tickets': active_tickets,
        'inactive_tickets': inactive_tickets,
        'monthly_stats': monthly_stats,
        'event_stats': event_stats,
        'recent_tickets': recent_tickets,
        'recent_checkins': recent_checkins,
        'current_year': current_year,
    }
    return render(request, 'tickets/dashboard.html', context)

@login_required
def checkin_stats(request):
    """Detailed check-in statistics"""
    # Overall statistics
    total_tickets = Ticket.objects.count()
    checked_in = Ticket.objects.filter(is_checked=True).count()
    not_checked = Ticket.objects.filter(is_checked=False).count()
    
    # Check-in rate
    checkin_rate = (checked_in / total_tickets * 100) if total_tickets > 0 else 0
    
    # Statistics by event
    event_checkin_stats = Ticket.objects.values(
        'event_name', 'event_date'
    ).annotate(
        total=Count('id'),
        checked=Count('id', filter=Q(is_checked=True)),
        not_checked=Count('id', filter=Q(is_checked=False))
    ).order_by('-total')
    
    # Daily check-in trends (last 30 days)
    thirty_days_ago = timezone.now() - timezone.timedelta(days=30)
    daily_stats = Ticket.objects.filter(
        updated_at__gte=thirty_days_ago,
        is_checked=True
    ).extra(
        {'checkin_date': "date(updated_at)"}
    ).values('checkin_date').annotate(
        daily_checkins=Count('id')
    ).order_by('checkin_date')
    
    # Location statistics
    location_stats = Ticket.objects.values('location').annotate(
        total=Count('id'),
        checked=Count('id', filter=Q(is_checked=True)),
        not_checked=Count('id', filter=Q(is_checked=False))
    ).order_by('-total')
    
    context = {
        'total_tickets': total_tickets,
        'checked_in': checked_in,
        'not_checked': not_checked,
        'checkin_rate': round(checkin_rate, 1),
        'event_checkin_stats': event_checkin_stats,
        'daily_stats': daily_stats,
        'location_stats': location_stats,
    }
    return render(request, 'tickets/checkin_stats.html', context)