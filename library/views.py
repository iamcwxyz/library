from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.db.models import Q
from datetime import timedelta
import csv
from io import TextIOWrapper

from .models import User, Student, Book, Transaction, VerificationCode
from .forms import (LoginForm, StudentIDVerificationForm, StudentRegistrationForm,
                   EmailVerificationForm, CSVUploadForm, BookForm, POSUserForm,
                   StudentSearchForm, ISBNSearchForm, TransactionCodeForm)


def user_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                if user.user_type == 'admin':
                    return redirect('admin_dashboard')
                elif user.user_type == 'pos':
                    return redirect('pos_home')
                else:
                    return redirect('student_dashboard')
            else:
                messages.error(request, 'Invalid username or password')
    else:
        form = LoginForm()
    
    return render(request, 'library/login.html', {'form': form})


def user_logout(request):
    logout(request)
    return redirect('login')


def verify_student_id(request):
    if request.method == 'POST':
        form = StudentIDVerificationForm(request.POST)
        if form.is_valid():
            student_id = form.cleaned_data['student_id']
            try:
                student = Student.objects.get(student_id=student_id)
                if student.user is not None:
                    messages.error(request, 'This student ID is already registered')
                    return redirect('verify_student_id')
                request.session['student_id'] = student_id
                return redirect('student_registration')
            except Student.DoesNotExist:
                messages.error(request, 'Student ID not found in the system. Please contact the admin.')
    else:
        form = StudentIDVerificationForm()
    
    return render(request, 'library/verify_student_id.html', {'form': form})


def student_registration(request):
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('verify_student_id')
    
    student = get_object_or_404(Student, student_id=student_id)
    
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            
            student = form.save(commit=False)
            student.save()
            
            user = User.objects.create_user(
                username=student_id,
                email=email,
                password=password,
                user_type='student'
            )
            student.user = user
            student.save()
            
            verification_code = VerificationCode.objects.create(student=student)
            
            send_mail(
                'Email Verification Code',
                f'Your verification code is: {verification_code.code}',
                settings.DEFAULT_FROM_EMAIL,
                [email],
                fail_silently=False,
            )
            
            request.session['student_id_for_verification'] = student_id
            messages.success(request, 'Registration successful! Please check your email for the verification code.')
            return redirect('email_verification')
    else:
        form = StudentRegistrationForm(instance=student)
    
    return render(request, 'library/student_registration.html', {
        'form': form,
        'student': student
    })


def email_verification(request):
    student_id = request.session.get('student_id_for_verification')
    if not student_id:
        return redirect('verify_student_id')
    
    student = get_object_or_404(Student, student_id=student_id)
    
    if request.method == 'POST':
        form = EmailVerificationForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code']
            try:
                verification = VerificationCode.objects.get(
                    student=student,
                    code=code,
                    is_used=False
                )
                if verification.is_valid():
                    verification.is_used = True
                    verification.save()
                    student.is_verified = True
                    student.save()
                    
                    del request.session['student_id']
                    del request.session['student_id_for_verification']
                    
                    messages.success(request, 'Email verified successfully! You can now login.')
                    return redirect('login')
                else:
                    messages.error(request, 'Verification code has expired. Please request a new one.')
            except VerificationCode.DoesNotExist:
                messages.error(request, 'Invalid verification code')
    else:
        form = EmailVerificationForm()
    
    return render(request, 'library/email_verification.html', {'form': form})


@login_required
def student_dashboard(request):
    if request.user.user_type != 'student':
        return redirect('dashboard')
    
    student = Student.objects.get(user=request.user)
    borrowed_books = Transaction.objects.filter(
        student=student,
        status='borrowed'
    ).select_related('book')
    
    history = Transaction.objects.filter(
        student=student
    ).select_related('book').order_by('-borrowed_date')[:10]
    
    search_query = request.GET.get('search', '')
    category = request.GET.get('category', '')
    
    books = Book.objects.all()
    if search_query:
        books = books.filter(
            Q(title__icontains=search_query) |
            Q(author__icontains=search_query) |
            Q(isbn__icontains=search_query)
        )
    if category:
        books = books.filter(category=category)
    
    categories = Book.objects.values_list('category', flat=True).distinct()
    
    context = {
        'student': student,
        'borrowed_books': borrowed_books,
        'history': history,
        'books': books,
        'categories': categories,
        'search_query': search_query,
        'selected_category': category
    }
    
    return render(request, 'library/student_dashboard.html', context)


@login_required
def admin_dashboard(request):
    if request.user.user_type != 'admin':
        return redirect('dashboard')
    
    total_students = Student.objects.count()
    total_books = Book.objects.count()
    total_borrowed = Transaction.objects.filter(status='borrowed').count()
    total_available = Book.objects.filter(copies_available__gt=0).count()
    
    recent_transactions = Transaction.objects.all().select_related('student', 'book').order_by('-borrowed_date')[:10]
    
    context = {
        'total_students': total_students,
        'total_books': total_books,
        'total_borrowed': total_borrowed,
        'total_available': total_available,
        'recent_transactions': recent_transactions
    }
    
    return render(request, 'library/admin_dashboard.html', context)


@login_required
def import_students_csv(request):
    if request.user.user_type != 'admin':
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = CSVUploadForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = request.FILES['csv_file']
            decoded_file = TextIOWrapper(csv_file.file, encoding='utf-8')
            reader = csv.DictReader(decoded_file)
            
            success_count = 0
            error_count = 0
            
            for row in reader:
                try:
                    student_id = row.get('student_id', '').strip()
                    last_name = row.get('last_name', '').strip()
                    first_name = row.get('first_name', '').strip()
                    middle_name = row.get('middle_name', '').strip()
                    course = row.get('course', '').strip()
                    year = row.get('year', '').strip()
                    section = row.get('section', '').strip()
                    
                    if student_id and last_name and first_name and course and year and section:
                        Student.objects.get_or_create(
                            student_id=student_id,
                            defaults={
                                'last_name': last_name,
                                'first_name': first_name,
                                'middle_name': middle_name,
                                'course': course,
                                'year': year,
                                'section': section
                            }
                        )
                        success_count += 1
                    else:
                        error_count += 1
                except Exception as e:
                    error_count += 1
            
            messages.success(request, f'Successfully imported {success_count} students. {error_count} errors.')
            return redirect('admin_dashboard')
    else:
        form = CSVUploadForm()
    
    return render(request, 'library/import_students.html', {'form': form})


@login_required
def manage_books(request):
    if request.user.user_type != 'admin':
        return redirect('dashboard')
    
    books = Book.objects.all().order_by('title')
    search_query = request.GET.get('search', '')
    
    if search_query:
        books = books.filter(
            Q(title__icontains=search_query) |
            Q(author__icontains=search_query) |
            Q(isbn__icontains=search_query)
        )
    
    return render(request, 'library/manage_books.html', {
        'books': books,
        'search_query': search_query
    })


@login_required
def add_book(request):
    if request.user.user_type != 'admin':
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = BookForm(request.POST)
        if form.is_valid():
            book = form.save(commit=False)
            book.copies_available = book.copies_total
            book.save()
            messages.success(request, 'Book added successfully!')
            return redirect('manage_books')
    else:
        form = BookForm()
    
    return render(request, 'library/add_book.html', {'form': form})


@login_required
def edit_book(request, book_id):
    if request.user.user_type != 'admin':
        return redirect('dashboard')
    
    book = get_object_or_404(Book, id=book_id)
    
    if request.method == 'POST':
        form = BookForm(request.POST, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, 'Book updated successfully!')
            return redirect('manage_books')
    else:
        form = BookForm(instance=book)
    
    return render(request, 'library/edit_book.html', {'form': form, 'book': book})


@login_required
def manage_students(request):
    if request.user.user_type != 'admin':
        return redirect('dashboard')
    
    students = Student.objects.all().order_by('last_name')
    search_query = request.GET.get('search', '')
    
    if search_query:
        students = students.filter(
            Q(student_id__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )
    
    return render(request, 'library/manage_students.html', {
        'students': students,
        'search_query': search_query
    })


@login_required
def create_pos_account(request):
    if request.user.user_type != 'admin':
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = POSUserForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            
            User.objects.create_user(
                username=username,
                password=password,
                user_type='pos'
            )
            messages.success(request, 'POS account created successfully!')
            return redirect('admin_dashboard')
    else:
        form = POSUserForm()
    
    return render(request, 'library/create_pos_account.html', {'form': form})


@login_required
def pos_home(request):
    if request.user.user_type != 'pos':
        return redirect('dashboard')
    
    return render(request, 'library/pos_home.html')


@login_required
def pos_borrow_book(request):
    if request.user.user_type != 'pos':
        return redirect('dashboard')
    
    if request.method == 'POST':
        if 'student_id' in request.POST:
            student_id = request.POST.get('student_id')
            try:
                student = Student.objects.get(student_id=student_id, is_verified=True)
                request.session['pos_student_id'] = student_id
                request.session['pos_books'] = []
                return render(request, 'library/pos_borrow_book.html', {
                    'student': student,
                    'step': 'add_books'
                })
            except Student.DoesNotExist:
                messages.error(request, 'Student ID not found or not verified')
        
        elif 'isbn' in request.POST:
            isbn = request.POST.get('isbn')
            student_id = request.session.get('pos_student_id')
            
            if not student_id:
                return redirect('pos_borrow_book')
            
            try:
                book = Book.objects.get(isbn=isbn)
                if not book.is_available():
                    messages.error(request, 'Book is not available')
                else:
                    books = request.session.get('pos_books', [])
                    books.append({
                        'id': book.id,
                        'isbn': book.isbn,
                        'title': book.title,
                        'author': book.author
                    })
                    request.session['pos_books'] = books
                    student = Student.objects.get(student_id=student_id)
                    
                    if 'add_another' in request.POST:
                        return render(request, 'library/pos_borrow_book.html', {
                            'student': student,
                            'books': books,
                            'step': 'add_books'
                        })
                    else:
                        return render(request, 'library/pos_borrow_book.html', {
                            'student': student,
                            'books': books,
                            'step': 'confirm'
                        })
            except Book.DoesNotExist:
                messages.error(request, 'Book with this ISBN not found')
                student = Student.objects.get(student_id=student_id)
                return render(request, 'library/pos_borrow_book.html', {
                    'student': student,
                    'step': 'add_books'
                })
        
        elif 'confirm_borrow' in request.POST:
            student_id = request.session.get('pos_student_id')
            books_data = request.session.get('pos_books', [])
            
            if not student_id or not books_data:
                return redirect('pos_borrow_book')
            
            student = Student.objects.get(student_id=student_id)
            transactions = []
            
            for book_data in books_data:
                book = Book.objects.get(id=book_data['id'])
                
                if book.is_available():
                    transaction_code = Transaction.generate_transaction_code(book.isbn)
                    due_date = timezone.now() + timedelta(days=7)
                    
                    transaction = Transaction.objects.create(
                        transaction_code=transaction_code,
                        student=student,
                        book=book,
                        due_date=due_date,
                        created_by=request.user
                    )
                    
                    book.copies_available -= 1
                    book.save()
                    
                    transactions.append(transaction)
            
            if student.user and student.user.email:
                email_content = f"Dear {student.get_full_name()},\n\n"
                email_content += "You have borrowed the following book(s):\n\n"
                for trans in transactions:
                    email_content += f"- {trans.book.title} (ISBN: {trans.book.isbn})\n"
                    email_content += f"  Transaction Code: {trans.transaction_code}\n"
                    email_content += f"  Due Date: {trans.due_date.strftime('%Y-%m-%d')}\n\n"
                
                send_mail(
                    'Library Book Borrowing Receipt',
                    email_content,
                    settings.DEFAULT_FROM_EMAIL,
                    [student.user.email],
                    fail_silently=True,
                )
            
            del request.session['pos_student_id']
            del request.session['pos_books']
            
            return render(request, 'library/pos_borrow_success.html', {
                'student': student,
                'transactions': transactions
            })
    
    return render(request, 'library/pos_borrow_book.html', {'step': 'student_id'})


@login_required
def pos_return_book(request):
    if request.user.user_type != 'pos':
        return redirect('dashboard')
    
    if request.method == 'POST':
        if 'transaction_code' in request.POST:
            transaction_code = request.POST.get('transaction_code')
            transactions = Transaction.objects.filter(
                transaction_code__startswith=transaction_code,
                status='borrowed'
            ).select_related('student', 'book')
            
            if transactions.exists():
                return render(request, 'library/pos_return_book.html', {
                    'transactions': transactions,
                    'step': 'confirm'
                })
            else:
                messages.error(request, 'No active borrowing found with this transaction code')
        
        elif 'return_books' in request.POST:
            transaction_ids = request.POST.getlist('transaction_ids')
            returned_transactions = []
            
            for trans_id in transaction_ids:
                transaction = Transaction.objects.get(id=trans_id)
                transaction.status = 'returned'
                transaction.return_date = timezone.now()
                transaction.save()
                
                transaction.book.copies_available += 1
                transaction.book.save()
                
                returned_transactions.append(transaction)
            
            if returned_transactions:
                student = returned_transactions[0].student
                
                if student.user and student.user.email:
                    email_content = f"Dear {student.get_full_name()},\n\n"
                    email_content += "You have successfully returned the following book(s):\n\n"
                    for trans in returned_transactions:
                        email_content += f"- {trans.book.title} (ISBN: {trans.book.isbn})\n"
                        email_content += f"  Transaction Code: {trans.transaction_code}\n"
                        email_content += f"  Returned Date: {trans.return_date.strftime('%Y-%m-%d')}\n\n"
                    
                    send_mail(
                        'Library Book Return Receipt',
                        email_content,
                        settings.DEFAULT_FROM_EMAIL,
                        [student.user.email],
                        fail_silently=True,
                    )
                
                return render(request, 'library/pos_return_success.html', {
                    'student': student,
                    'transactions': returned_transactions
                })
    
    return render(request, 'library/pos_return_book.html', {'step': 'transaction_code'})


@login_required
def dashboard(request):
    if request.user.user_type == 'admin':
        return redirect('admin_dashboard')
    elif request.user.user_type == 'pos':
        return redirect('pos_home')
    else:
        return redirect('student_dashboard')


@login_required
def student_settings(request):
    if request.user.user_type != 'student':
        return redirect('dashboard')
    
    student = Student.objects.get(user=request.user)
    
    if request.method == 'POST':
        student.phone_number = request.POST.get('phone_number', student.phone_number)
        
        if 'profile_photo' in request.FILES:
            student.profile_photo = request.FILES['profile_photo']
        
        email = request.POST.get('email')
        if email and email != request.user.email:
            request.user.email = email
            request.user.save()
        
        password = request.POST.get('password')
        if password:
            request.user.set_password(password)
            request.user.save()
            messages.success(request, 'Password updated. Please login again.')
            return redirect('login')
        
        student.save()
        messages.success(request, 'Settings updated successfully!')
        return redirect('student_settings')
    
    return render(request, 'library/student_settings.html', {'student': student})


@login_required
def admin_settings(request):
    if request.user.user_type != 'admin':
        return redirect('dashboard')
    
    if request.method == 'POST':
        email = request.POST.get('email')
        if email:
            request.user.email = email
            request.user.save()
        
        password = request.POST.get('password')
        if password:
            request.user.set_password(password)
            request.user.save()
            messages.success(request, 'Password updated. Please login again.')
            return redirect('login')
        
        messages.success(request, 'Settings updated successfully!')
        return redirect('admin_settings')
    
    return render(request, 'library/admin_settings.html')
