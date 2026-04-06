from django.shortcuts import redirect
from django.http import HttpRequest, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from functools import wraps


def redirect_authenticated_user(view_func):
    def wrapper(request: HttpRequest, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return wrapper


def role_required(*allowed_roles):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapper(request: HttpRequest, *args, **kwargs):
            if request.user.role not in allowed_roles:
                return HttpResponseForbidden('You are not allowed to access this resource.')
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


client_required = role_required('client')
freelancer_required = role_required('freelancer')