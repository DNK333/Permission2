from django.urls import path

from . import views


app_name = "courses"

urlpatterns = [
    path("courses/", views.course_collection, name="course-list"),
    path("courses/<int:course_id>/", views.course_detail, name="course-detail"),
]
