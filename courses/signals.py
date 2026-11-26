from django.contrib.auth.models import Group, Permission
from django.db import router


GROUP_PERMISSIONS = {
    "Students": ("view_course",),
    "Teachers": ("view_course", "add_course", "change_course"),
    "Administrators": (
        "view_course",
        "add_course",
        "change_course",
        "delete_course",
    ),
}


def create_course_groups(sender, using, **kwargs):
    if not router.allow_migrate_model(using, Group):
        return

    for group_name, permission_codenames in GROUP_PERMISSIONS.items():
        group, _ = Group.objects.using(using).get_or_create(name=group_name)
        permissions = Permission.objects.using(using).filter(
            content_type__app_label="courses",
            codename__in=permission_codenames,
        )
        group.permissions.set(permissions)
