from django.urls import path
from . import views

urlpatterns = [
    path('', views.post_list, name='post_list'),
    path('post/<int:post_id>/', views.post_detail, name='post_detail'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('vote/<int:post_id>/<str:action>/', views.vote, name='vote'),
    path('create/', views.create_post, name='create_post'),
    path('user/<str:username>/', views.user_profile, name='user_profile'),
    path('notifications/', views.get_notifications, name='get_notifications'),
    path('notifications/all/', views.notifications_page, name='notifications_page'),
    path('notification/<int:notification_id>/', views.mark_notification_read, name='mark_notification'),
]
