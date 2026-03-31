import json
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import AdminCredential, Order, OrderItem, Product, SyncUser


def is_logged_in(request):
    return bool(request.session.get('user_id'))


def current_user(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return None
    try:
        return SyncUser.objects.get(id=user_id)
    except SyncUser.DoesNotExist:
        request.session.flush()
        return None


def require_login(request):
    if not is_logged_in(request):
        messages.error(request, 'Please login first to continue.')
        return redirect('login')
    return None


def is_admin_logged_in(request):
    return bool(request.session.get('admin_id'))


def require_admin(request):
    if not is_admin_logged_in(request):
        messages.error(request, 'Please login as admin first.')
        return redirect('admin_login')
    return None


def Home(request):
    latest_products = Product.objects.all().order_by('-id')[:8]
    return render(request, 'home.html', {'latest_products': latest_products})


def category(request):
    latest_products = Product.objects.all().order_by('-id')
    return render(request, 'categories.html', {'latest_products': latest_products})


def protein(request):
    return render(request, 'protein.html')


def supplement(request):
    return render(request, 'supplements.html')


def cart(request):
    return render(request, 'cart.html', {'is_logged_in': is_logged_in(request)})


def contact(request):
    return render(request, 'contact.html')


def rawwhey(request):
    return render(request, 'rawwhey.html')


def gainer(request):
    return render(request, 'mass_gainer.html')


def post(request):
    return render(request, 'post.html')


def shaker(request):
    return render(request, 'accesories.html')


def vitamin(request):
    return render(request, 'vitamins.html')


def fitfood(request):
    return render(request, 'fitfood.html')


def register(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        gender = request.POST.get('gender', '').strip()
        password = request.POST.get('password', '').strip()

        if not all([username, email, phone, password]):
            messages.error(request, 'Please fill all required fields.')
            return redirect('register')

        if SyncUser.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return redirect('register')

        if SyncUser.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')
            return redirect('register')

        SyncUser.objects.create(
            username=username,
            email=email,
            phone=phone,
            address=address,
            recent_address=address,
            gender=gender,
            password=password,
        )
        messages.success(request, 'Registration successful! Please login.')
        return redirect('login')

    return render(request, 'register.html')


def login(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        user = SyncUser.objects.filter(username=username, password=password).first()
        if user:
            request.session['user_id'] = user.id
            request.session['username'] = user.username
            request.session['email'] = user.email
            return redirect('home')

        messages.error(request, 'Invalid username or password.')

    return render(request, 'login.html')


def profile(request):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect

    user = current_user(request)
    if request.method == 'POST':
        new_username = request.POST.get('username', '').strip()
        new_email = request.POST.get('email', '').strip()
        if SyncUser.objects.exclude(id=user.id).filter(username=new_username).exists():
            messages.error(request, 'Username already taken.')
            return redirect('profile')
        if SyncUser.objects.exclude(id=user.id).filter(email=new_email).exists():
            messages.error(request, 'Email already taken.')
            return redirect('profile')

        user.username = new_username
        user.email = new_email
        user.phone = request.POST.get('phone', '').strip()
        user.address = request.POST.get('address', '').strip()
        user.gender = request.POST.get('gender', '').strip()
        if user.address:
            user.recent_address = user.address
        user.save()
        request.session['username'] = user.username
        request.session['email'] = user.email
        messages.success(request, 'Profile updated successfully.')
        return redirect('profile')

    return render(request, 'profile.html', {'user_obj': user})


def logout_view(request):
    request.session.pop('user_id', None)
    request.session.pop('username', None)
    request.session.pop('email', None)
    messages.success(request, 'Logout successful!')
    return redirect('home')


def checkout(request):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect
    return render(request, 'checkout.html', {'user_obj': current_user(request)})


def dashboard(request):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect
    user = current_user(request)
    recent_orders = Order.objects.filter(user=user).prefetch_related('items')[:3]
    return render(request, 'dashboard.html', {'recent_orders': recent_orders, 'user_obj': user})


def orders(request):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect

    user = current_user(request)
    user_orders = Order.objects.filter(user=user).prefetch_related('items')
    return render(request, 'orders.html', {'orders': user_orders})


def track_order(request, order_id):
    login_redirect = require_login(request)
    if login_redirect:
        return login_redirect

    user = current_user(request)
    order = get_object_or_404(Order.objects.prefetch_related('items'), id=order_id, user=user)
    return render(request, 'track_order.html', {'order': order})


@require_POST
def place_order(request):
    if not is_logged_in(request):
        return JsonResponse({'ok': False, 'message': 'Please login first.'}, status=401)

    user = current_user(request)
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'message': 'Invalid order data.'}, status=400)

    cart_items = payload.get('cart', [])
    full_name = payload.get('name', '').strip()
    phone = payload.get('phone', '').strip()
    city = payload.get('city', '').strip()
    pincode = payload.get('pincode', '').strip()
    address = payload.get('address', '').strip()

    if not all([full_name, phone, city, pincode, address]):
        return JsonResponse({'ok': False, 'message': 'Please fill delivery address.'}, status=400)

    if not cart_items:
        return JsonResponse({'ok': False, 'message': 'Your cart is empty.'}, status=400)

    subtotal = Decimal('0.00')
    normalized_items = []
    for item in cart_items:
        name = str(item.get('name', '')).strip()
        qty = int(item.get('qty', 1) or 1)
        price = Decimal(str(item.get('price', 0) or 0))
        image = str(item.get('image', '')).strip()
        if not name or qty < 1:
            continue
        subtotal += price * qty
        normalized_items.append({'name': name, 'qty': qty, 'price': price, 'image': image})

    if not normalized_items:
        return JsonResponse({'ok': False, 'message': 'No valid items found in cart.'}, status=400)

    shipping = Decimal('0.00') if subtotal > Decimal('2000') else Decimal('100.00')
    total = subtotal + shipping

    order = Order.objects.create(
        user=user,
        full_name=full_name,
        phone=phone,
        city=city,
        pincode=pincode,
        address=address,
        subtotal=subtotal,
        shipping=shipping,
        total_amount=total,
        status='Pending',
        payment_method='COD',
    )

    OrderItem.objects.bulk_create([
        OrderItem(
            order=order,
            product_name=item['name'],
            price=item['price'],
            quantity=item['qty'],
            image=item['image'],
        )
        for item in normalized_items
    ])

    user.recent_address = address
    if not user.address:
        user.address = address
    user.phone = phone or user.phone
    user.save()

    return JsonResponse({
        'ok': True,
        'message': 'Order placed successfully!',
        'redirect_url': f'/track-order/{order.id}/',
        'order_id': order.id,
    })


def admin_login(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        admin_user = AdminCredential.objects.filter(username=username, password=password, is_active=True).first()
        if admin_user:
            request.session['admin_id'] = admin_user.id
            request.session['admin_username'] = admin_user.username
            messages.success(request, 'Admin login successful.')
            return redirect('adashboard')
        messages.error(request, 'Invalid admin credentials.')
    return render(request, 'admin_login.html')


def admin_logout(request):
    request.session.pop('admin_id', None)
    request.session.pop('admin_username', None)
    messages.success(request, 'Admin logout successful.')
    return redirect('admin_login')


def adashboard(request):
    admin_redirect = require_admin(request)
    if admin_redirect:
        return admin_redirect

    total_users = SyncUser.objects.count()
    total_products = Product.objects.count()
    total_orders = Order.objects.count()
    total_revenue = Order.objects.aggregate(total=Sum('total_amount'))['total'] or 0
    recent_orders = Order.objects.select_related('user').prefetch_related('items')[:5]
    return render(request, 'a_dashboard.html', {
        'total_users': total_users,
        'total_products': total_products,
        'total_orders': total_orders,
        'total_revenue': total_revenue,
        'recent_orders': recent_orders,
    })


def users_page(request):
    admin_redirect = require_admin(request)
    if admin_redirect:
        return admin_redirect

    if request.method == 'POST' and request.POST.get('action') == 'delete':
        user = get_object_or_404(SyncUser, id=request.POST.get('user_id'))
        user.delete()
        messages.success(request, 'User deleted successfully.')
        return redirect('users')

    users = SyncUser.objects.all().order_by('-id')
    return render(request, 'users.html', {'users': users})


def products_page(request):
    admin_redirect = require_admin(request)
    if admin_redirect:
        return admin_redirect

    edit_product = None
    edit_id = request.GET.get('edit')
    if edit_id:
        edit_product = get_object_or_404(Product, id=edit_id)

    if request.method == 'POST':
        action = request.POST.get('action', '').strip()

        if action in ['create', 'update']:
            name = request.POST.get('name', '').strip()
            raw_price = request.POST.get('price', '0').strip()
            category = request.POST.get('category', '').strip()
            image = request.POST.get('image', '').strip()

            if not name or not raw_price:
                messages.error(request, 'Product name and price are required.')
                return redirect('products')

            try:
                parsed_price = Decimal(raw_price)
            except (InvalidOperation, TypeError):
                messages.error(request, 'Please enter a valid product price.')
                return redirect('products')

            if action == 'create':
                Product.objects.create(name=name, price=parsed_price, category=category, image=image)
                messages.success(request, 'Product added successfully. It is now visible on the website.')
            else:
                product = get_object_or_404(Product, id=request.POST.get('product_id'))
                product.name = name
                product.price = parsed_price
                product.category = category
                product.image = image
                product.save()
                messages.success(request, 'Product updated successfully.')
            return redirect('products')

        if action == 'delete':
            product = get_object_or_404(Product, id=request.POST.get('product_id'))
            product_name = product.name
            product.delete()
            messages.success(request, f'{product_name} deleted successfully and removed from the website.')
            return redirect('products')

    products = Product.objects.all().order_by('-id')
    return render(request, 'products.html', {'products': products, 'edit_product': edit_product})


def admin_orders(request):
    admin_redirect = require_admin(request)
    if admin_redirect:
        return admin_redirect

    if request.method == 'POST':
        action = request.POST.get('action')
        order = get_object_or_404(Order, id=request.POST.get('order_id'))
        if action == 'status':
            status = request.POST.get('status', '').strip()
            if status in dict(Order.STATUS_CHOICES):
                order.status = status
                order.save()
                messages.success(request, 'Order status updated.')
        elif action == 'delete':
            order.delete()
            messages.success(request, 'Order deleted successfully.')
        return redirect('admin_orders')

    all_orders = Order.objects.select_related('user').prefetch_related('items').all()
    return render(request, 'admin_orders.html', {'orders': all_orders, 'status_choices': Order.STATUS_CHOICES})
