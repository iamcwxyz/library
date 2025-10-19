from django.contrib import admin
from .models import User, Student, Book, Transaction, VerificationCode


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['username', 'email', 'user_type', 'is_active', 'date_joined']
    list_filter = ['user_type', 'is_active']
    search_fields = ['username', 'email']


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['student_id', 'get_full_name', 'course', 'year', 'section', 'is_verified']
    list_filter = ['course', 'year', 'is_verified']
    search_fields = ['student_id', 'first_name', 'last_name']
    
    def get_full_name(self, obj):
        return obj.get_full_name()
    get_full_name.short_description = 'Full Name'


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ['isbn', 'title', 'author', 'category', 'copies_available', 'copies_total']
    list_filter = ['category']
    search_fields = ['isbn', 'title', 'author']


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_code', 'student', 'book', 'borrowed_date', 'due_date', 'status']
    list_filter = ['status', 'borrowed_date']
    search_fields = ['transaction_code', 'student__student_id', 'book__title']
    date_hierarchy = 'borrowed_date'


@admin.register(VerificationCode)
class VerificationCodeAdmin(admin.ModelAdmin):
    list_display = ['student', 'code', 'created_at', 'expires_at', 'is_used']
    list_filter = ['is_used', 'created_at']
    search_fields = ['student__student_id', 'code']
