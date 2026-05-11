from django.urls import path
from . import views

urlpatterns = [
    path('', views.index_view, name='index'),
    path('sync/', views.sync_view, name='sync_view'),
    path('naive-async/', views.naive_async_view, name='naive_async_view'),
    path('true-async/', views.true_async_view, name='true_async_view'),
    path('sync-error/', views.sync_error_view, name='sync_error_view'),
    path('resilient-async/', views.resilient_async_view, name='resilient_async_view'),
]
