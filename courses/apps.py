from django.apps import AppConfig


class CoursesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "courses"

    def ready(self):
        from django.db.models.signals import post_migrate

        from .signals import create_course_groups

        post_migrate.connect(
            create_course_groups,
            sender=self,
            dispatch_uid="courses.create_course_groups",
        )
