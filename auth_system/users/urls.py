from django.urls import path
from .views import RegisterView, LoginView, LogoutView, ProfileView, AccessRuleListCreate, AccessRuleDetail

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('profile/', ProfileView.as_view(), name='profile'),

    # админ управление
    path('access-rules/', AccessRuleListCreate.as_view(), name='access_rules_list'),
    path('access-rules/<int:pk>/', AccessRuleDetail.as_view(), name='access_rule_detail'),
]
