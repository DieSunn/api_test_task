from django.core.management.base import BaseCommand
from users.models import Role, BusinessElement, AccessRoleRule, User, UserRole
import bcrypt

class Command(BaseCommand):
    help = "Create demo roles/elements/rules and users"

    def handle(self, *args, **kwargs):
        # Roles
        admin_role, _ = Role.objects.get_or_create(name='admin')
        user_role, _ = Role.objects.get_or_create(name='user')
        manager_role, _ = Role.objects.get_or_create(name='manager')

        # Business elements
        products_elem, _ = BusinessElement.objects.get_or_create(name='products')
        users_elem, _ = BusinessElement.objects.get_or_create(name='users')

        # Rules: admin - full
        AccessRoleRule.objects.update_or_create(
            role=admin_role, element=products_elem,
            defaults={
                "read_permission": True, "read_all_permission": True,
                "create_permission": True,
                "update_permission": True, "update_all_permission": True,
                "delete_permission": True, "delete_all_permission": True
            }
        )
        AccessRoleRule.objects.update_or_create(
            role=admin_role, element=users_elem,
            defaults={
                "read_permission": True, "read_all_permission": True,
                "create_permission": True,
                "update_permission": True, "update_all_permission": True,
                "delete_permission": True, "delete_all_permission": True
            }
        )

        # user - can create and read own objects
        AccessRoleRule.objects.update_or_create(
            role=user_role, element=products_elem,
            defaults={
                "read_permission": True, "read_all_permission": False,
                "create_permission": True,
                "update_permission": True, "update_all_permission": False,
                "delete_permission": False, "delete_all_permission": False
            }
        )

        # demo admin user
        if not User.objects.filter(email='admin@example.com').exists():
            ph = bcrypt.hashpw('adminpass'.encode(), bcrypt.gensalt()).decode()
            u = User.objects.create(first_name='Admin', email='admin@example.com', password_hash=ph)
            UserRole.objects.get_or_create(user=u, role=admin_role)
            self.stdout.write("Created admin@example.com / adminpass")

        if not User.objects.filter(email='user@example.com').exists():
            ph = bcrypt.hashpw('userpass'.encode(), bcrypt.gensalt()).decode()
            u = User.objects.create(first_name='User', email='user@example.com', password_hash=ph)
            UserRole.objects.get_or_create(user=u, role=user_role)
            self.stdout.write("Created user@example.com / userpass")
