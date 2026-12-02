"""
URL mappings for the User API
"""
from django.urls import path
from users import views


app_name = 'users'

urlpatterns = [
    path('register/', views.RegisterUserView.as_view(), name='register'),
    path('login/', views.CreateTokenView.as_view(), name='login'),
    path('logout/', views.LogoutUserView.as_view(), name='logout'),

    path('all/', views.ListUsersView.as_view(), name='all'),
    path('me/', views.ManageUserView.as_view(), name='me'),

    path('<uuid:pk>/promote/', views.PromoteUserView.as_view(), name='promote'),
    path('<uuid:pk>/demote/', views.DemoteUserView.as_view(), name='demote'),
    path('<uuid:pk>/deactivate/',
         views.DeactivateUserView.as_view(), name='deactivate')
]
