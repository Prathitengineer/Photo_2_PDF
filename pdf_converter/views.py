from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.core.files.storage import FileSystemStorage
from django.conf import settings
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .forms import PhotoUploadForm, PhotoSequenceForm, SimpleUserCreationForm, SimpleAuthenticationForm
from .models import Photo, GuestAccount
import os
import uuid
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.utils import ImageReader
from PIL import Image
import tempfile
import re
import random
import string

def generate_guest_id():
    """Generate a 5-digit guest ID"""
    return ''.join(random.choices(string.digits, k=5))

def get_or_create_guest_account(request):
    """Get existing guest account or create new one"""
    if request.user.is_authenticated:
        return None
    
    guest_id = request.session.get('guest_id')
    if guest_id:
        try:
            guest_account = GuestAccount.objects.get(guest_id=guest_id, is_active=True)
            guest_account.last_activity = timezone.now()
            guest_account.save()
            return guest_account
        except GuestAccount.DoesNotExist:
            pass
    
    # Create new guest account
    while True:
        guest_id = generate_guest_id()
        if not GuestAccount.objects.filter(guest_id=guest_id).exists():
            break
    
    guest_account = GuestAccount.objects.create(guest_id=guest_id)
    request.session['guest_id'] = guest_id
    return guest_account

def cleanup_guest_data(guest_id):
    """Clean up guest data by guest ID"""
    try:
        guest_account = GuestAccount.objects.get(guest_id=guest_id)
        Photo.cleanup_guest_photos(guest_account)
        guest_account.is_active = False
        guest_account.save()
        return True
    except GuestAccount.DoesNotExist:
        return False

def home(request):
    # If user is already authenticated or has guest session, redirect to upload
    if request.user.is_authenticated or 'guest_id' in request.session:
        return redirect('upload_photos')
    
    return render(request, 'pdf_converter/home.html')

def signup(request):
    # If already logged in or guest, redirect to upload
    if request.user.is_authenticated or 'guest_id' in request.session:
        return redirect('upload_photos')
        
    if request.method == 'POST':
        form = SimpleUserCreationForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                login(request, user)
                messages.success(request, f'Welcome {user.username}! Account created successfully.')
                return redirect('upload_photos')
            except Exception as e:
                messages.error(request, 'Error creating account. Please try again.')
        else:
            if 'username' in form.errors:
                messages.error(request, 'Username already exists or is invalid.')
            elif 'password2' in form.errors:
                messages.error(request, 'Passwords do not match.')
    else:
        form = SimpleUserCreationForm()
    
    return render(request, 'pdf_converter/signup.html', {'form': form})

def user_login(request):
    # If already logged in or guest, redirect to upload
    if request.user.is_authenticated or 'guest_id' in request.session:
        return redirect('upload_photos')
        
    if request.method == 'POST':
        form = SimpleAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                # Clean up guest session if exists
                if 'guest_id' in request.session:
                    guest_id = request.session['guest_id']
                    cleanup_guest_data(guest_id)
                    del request.session['guest_id']
                messages.success(request, f'Welcome back, {username}!')
                return redirect('upload_photos')
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = SimpleAuthenticationForm()
    
    return render(request, 'pdf_converter/login.html', {'form': form})

def user_logout(request):
    # Clean up guest data if exists
    if 'guest_id' in request.session:
        guest_id = request.session['guest_id']
        cleanup_guest_data(guest_id)
        del request.session['guest_id']
    
    # Clean up user data if wanted (optional - uncomment if you want to delete user files on logout)
    # if request.user.is_authenticated:
    #     Photo.cleanup_user_photos(request.user)
    
    logout(request)
    messages.success(request, 'You have been logged out successfully. All your uploaded files have been deleted.')
    return redirect('home')

def guest_login(request):
    """Create a guest account and redirect directly to upload"""
    guest_account = get_or_create_guest_account(request)
    messages.success(request, f'Welcome! Your guest ID is: {guest_account.guest_id}. All files will be deleted when you close the browser.')
    return redirect('upload_photos')

def upload_photos(request):
    # Redirect to home if no session (neither user nor guest)
    if not request.user.is_authenticated and not request.session.get('guest_id'):
        messages.info(request, 'Please sign in or continue as guest to upload photos.')
        return redirect('home')
    
    if request.method == 'POST':
        form = PhotoUploadForm(request.POST, request.FILES)
        if form.is_valid():
            # Get or create guest account for anonymous users
            guest_account = None
            if not request.user.is_authenticated:
                guest_account = get_or_create_guest_account(request)
                if not guest_account:
                    messages.error(request, 'Guest session expired. Please start again.')
                    return redirect('home')
            
            # Clear existing photos for this user/guest
            if request.user.is_authenticated:
                Photo.objects.filter(user=request.user).delete()
            else:
                Photo.objects.filter(guest_account=guest_account).delete()
            
            # Save new photos
            files = request.FILES.getlist('images')
            photo_count = 0
            for i, file in enumerate(files):
                try:
                    photo = Photo(
                        user=request.user if request.user.is_authenticated else None,
                        guest_account=guest_account if not request.user.is_authenticated else None,
                        image=file,
                        original_name=file.name,
                        order=i + 1
                    )
                    photo.save()
                    photo_count += 1
                except Exception as e:
                    print(f"Error saving photo: {e}")
                    continue
            
            messages.success(request, f'Successfully uploaded {photo_count} photos!')
            return redirect('arrange_sequence')
        else:
            messages.error(request, 'Please select valid image files.')
    else:
        form = PhotoUploadForm()
    
    context = {
        'form': form,
        'is_guest': not request.user.is_authenticated and 'guest_id' in request.session
    }
    return render(request, 'pdf_converter/upload.html', context)

def arrange_sequence(request):
    # Redirect to home if no session
    if not request.user.is_authenticated and not request.session.get('guest_id'):
        messages.info(request, 'Please sign in or continue as guest to arrange photos.')
        return redirect('home')
    
    # Get photos for current user/guest
    if request.user.is_authenticated:
        photos = Photo.objects.filter(user=request.user).order_by('order')
    else:
        guest_account = get_or_create_guest_account(request)
        if not guest_account:
            messages.error(request, 'Guest session expired. Please start again.')
            return redirect('home')
        photos = Photo.objects.filter(guest_account=guest_account).order_by('order')
    
    if not photos:
        messages.warning(request, 'Please upload photos first.')
        return redirect('upload_photos')
    
    if request.method == 'POST':
        # For the simple form without using PhotoSequenceForm
        pdf_name = request.POST.get('pdf_name', 'converted_photos')
        
        # Update photo sequences
        for photo in photos:
            order_key = f'order_{photo.id}'
            if order_key in request.POST:
                try:
                    photo.order = int(request.POST[order_key])
                    photo.save()
                except ValueError:
                    pass
        
        # Store PDF name in session
        request.session['pdf_name'] = pdf_name
        
        return redirect('generate_pdf')
    
    context = {
        'photos': photos,
        'is_guest': not request.user.is_authenticated and 'guest_id' in request.session
    }
    return render(request, 'pdf_converter/arrange.html', context)

def generate_pdf(request):
    # Redirect to home if no session
    if not request.user.is_authenticated and not request.session.get('guest_id'):
        messages.info(request, 'Please sign in or continue as guest to generate PDF.')
        return redirect('home')
    
    # Get photos for current user/guest
    if request.user.is_authenticated:
        photos = Photo.objects.filter(user=request.user).order_by('order')
    else:
        guest_account = get_or_create_guest_account(request)
        if not guest_account:
            messages.error(request, 'Guest session expired. Please start again.')
            return redirect('home')
        photos = Photo.objects.filter(guest_account=guest_account).order_by('order')
    
    if not photos:
        messages.warning(request, 'Please upload photos first.')
        return redirect('upload_photos')
    
    # Get PDF name from session or use default
    pdf_name = request.session.get('pdf_name', 'converted_photos')
    
    # Clean the filename - remove any invalid characters
    pdf_name = re.sub(r'[^a-zA-Z0-9_\-\s]', '', pdf_name)
    
    # If empty after cleaning, use default
    if not pdf_name.strip():
        pdf_name = 'converted_photos'
    
    # Ensure it has .pdf extension
    if not pdf_name.lower().endswith('.pdf'):
        pdf_name += '.pdf'
    
    # Create PDF in memory
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    
    page_width, page_height = A4
    
    for photo in photos:
        # Open image using PIL to maintain quality
        img_path = photo.image.path
        with Image.open(img_path) as img:
            # Convert to RGB if necessary
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Calculate dimensions to fit page while maintaining aspect ratio
            img_width, img_height = img.size
            scale_width = page_width * 0.9 / img_width
            scale_height = page_height * 0.9 / img_height
            scale = min(scale_width, scale_height)
            
            new_width = img_width * scale
            new_height = img_height * scale
            
            # Center image on page
            x = (page_width - new_width) / 2
            y = (page_height - new_height) / 2
            
            # Save temporary image
            with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as temp_file:
                img.save(temp_file, format='JPEG', quality=95)
                temp_path = temp_file.name
            
            # Add image to PDF
            pdf.drawImage(ImageReader(temp_path), x, y, new_width, new_height)
            
            # Clean up temporary file
            os.unlink(temp_path)
        
        pdf.showPage()
    
    pdf.save()
    
    # Prepare response
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    
    # Set the custom filename in Content-Disposition header
    response['Content-Disposition'] = f'attachment; filename="{pdf_name}"'
    
    # Clean up session
    if 'pdf_name' in request.session:
        del request.session['pdf_name']
    
    # Auto-cleanup for guest accounts after download (optional)
    # if not request.user.is_authenticated and 'guest_id' in request.session:
    #     guest_id = request.session['guest_id']
    #     cleanup_guest_data(guest_id)
    #     del request.session['guest_id']
    
    return response