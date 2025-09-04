from .models import UserRole, AccessRoleRule, BusinessElement
from django.db.models import Q

def get_user_roles(user):
    return [ur.role for ur in user.user_roles.select_related('role').all()]

def is_admin(user):
    return user.user_roles.filter(role__name__iexact='admin').exists()

def check_permission(user, element_name, action, obj=None):
    """
    action: 'read'|'create'|'update'|'delete'
    obj: optional — объект с owner полем (например product.owner)
    Возвращает True/False.
    """
    if user is None or not getattr(user, 'is_active', False):
        return False

    try:
        element = BusinessElement.objects.get(name=element_name)
    except BusinessElement.DoesNotExist:
        return False

    # собираем все правила для ролей пользователя
    role_ids = user.user_roles.values_list('role_id', flat=True)
    rules = AccessRoleRule.objects.filter(role_id__in=role_ids, element=element)

    # если у кого-то из ролей есть глобальное разрешение — сразу True
    for r in rules:
        if action == 'read':
            if r.read_all_permission:
                return True
            if r.read_permission and obj is None:
                # read without object -> allowed
                return True
            if r.read_permission and obj is not None:
                # owner-based read
                owner = getattr(obj, 'owner', None)
                if owner is not None and owner.id == user.id:
                    return True
        if action == 'create':
            if r.create_permission:
                return True
        if action == 'update':
            if r.update_all_permission:
                return True
            if r.update_permission and obj is not None:
                owner = getattr(obj, 'owner', None)
                if owner is not None and owner.id == user.id:
                    return True
        if action == 'delete':
            if r.delete_all_permission:
                return True
            if r.delete_permission and obj is not None:
                owner = getattr(obj, 'owner', None)
                if owner is not None and owner.id == user.id:
                    return True
    return False
