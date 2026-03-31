from django.contrib import admin
from django.urls import path
from syncflexApp import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.Home, name='home'),
    path('category/', views.category, name='category'),
    path('protein/', views.protein, name='protein'),
    path('supplement/', views.supplement, name='supplement'),
    path('cart/', views.cart, name='cart'),
    path('contact/', views.contact, name='contact'),
    path('rawwhey/', views.rawwhey, name='rawwhey'),
    path('gainer/', views.gainer, name='gainer'),
    path('post/', views.post, name='post'),
    path('fitfood/', views.fitfood, name='fitfood'),
    path('shaker/', views.shaker, name='shaker'),
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('checkout/', views.checkout, name='checkout'),
    path('place-order/', views.place_order, name='place_order'),
    path('my_orders/', views.orders, name='my_orders'),
    path('track-order/<int:order_id>/', views.track_order, name='track_order'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/', views.profile, name='profile'),
    path('sf-admin/login/', views.admin_login, name='admin_login'),
    path('sf-admin/logout/', views.admin_logout, name='admin_logout'),
    path('sf-admin/dashboard/', views.adashboard, name='adashboard'),
    path('sf-admin/users/', views.users_page, name='users'),
    path('sf-admin/products/', views.products_page, name='products'),
    path('sf-admin/orders/', views.admin_orders, name='admin_orders'),
]
