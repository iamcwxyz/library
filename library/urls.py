from django.urls import path
from . import views

urlpatterns = [
    path('', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('verify/', views.verify_student_id, name='verify_student_id'),
    path('register/', views.student_registration, name='student_registration'),
    path('verify-email/', views.email_verification, name='email_verification'),
    
    path('dashboard/', views.dashboard, name='dashboard'),
    
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/settings/', views.student_settings, name='student_settings'),
    
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/import-students/', views.import_students_csv, name='import_students_csv'),
    path('admin/books/', views.manage_books, name='manage_books'),
    path('admin/books/add/', views.add_book, name='add_book'),
    path('admin/books/edit/<int:book_id>/', views.edit_book, name='edit_book'),
    path('admin/students/', views.manage_students, name='manage_students'),
    path('admin/create-pos/', views.create_pos_account, name='create_pos_account'),
    path('admin/settings/', views.admin_settings, name='admin_settings'),
    
    path('pos/home/', views.pos_home, name='pos_home'),
    path('pos/borrow/', views.pos_borrow_book, name='pos_borrow_book'),
    path('pos/return/', views.pos_return_book, name='pos_return_book'),
]
