import json
from json import JSONDecodeError

from django.http import HttpResponse, JsonResponse

from .models import Course


def _has_permission(user, permission):
    return user.is_authenticated and user.has_perm(permission)


def _parse_payload(request):
    try:
        payload = json.loads(request.body)
    except (JSONDecodeError, UnicodeDecodeError):
        return None, JsonResponse({"error": "Request body must be valid JSON."}, status=400)

    if not isinstance(payload, dict):
        return None, JsonResponse({"error": "JSON body must be an object."}, status=400)
    return payload, None


def _serialize_course(course):
    return {
        "id": course.pk,
        "title": course.title,
        "description": course.description,
        "created_by": course.created_by_id,
        "created_at": course.created_at.isoformat(),
        "updated_at": course.updated_at.isoformat(),
    }


def course_collection(request):
    if request.method == "GET":
        if not _has_permission(request.user, "courses.view_course"):
            return JsonResponse({"error": "Permission denied."}, status=403)
        return JsonResponse(
            [_serialize_course(course) for course in Course.objects.all()],
            safe=False,
        )

    if request.method == "POST":
        if not _has_permission(request.user, "courses.add_course"):
            return JsonResponse({"error": "Permission denied."}, status=403)

        payload, error = _parse_payload(request)
        if error:
            return error

        title = payload.get("title")
        description = payload.get("description", "")
        if not isinstance(title, str) or not title.strip():
            return JsonResponse({"error": "'title' is required."}, status=400)
        if not isinstance(description, str):
            return JsonResponse({"error": "'description' must be a string."}, status=400)

        course = Course.objects.create(
            title=title.strip(),
            description=description,
            created_by=request.user,
        )
        return JsonResponse(_serialize_course(course), status=201)

    return JsonResponse({"error": "Method not allowed."}, status=405)


def course_detail(request, course_id):
    if request.method == "GET":
        if not _has_permission(request.user, "courses.view_course"):
            return JsonResponse({"error": "Permission denied."}, status=403)
    elif request.method in ("PUT", "PATCH"):
        if not _has_permission(request.user, "courses.change_course"):
            return JsonResponse({"error": "Permission denied."}, status=403)
    elif request.method == "DELETE":
        if not _has_permission(request.user, "courses.delete_course"):
            return JsonResponse({"error": "Permission denied."}, status=403)
    else:
        return JsonResponse({"error": "Method not allowed."}, status=405)

    try:
        course = Course.objects.get(pk=course_id)
    except Course.DoesNotExist:
        return JsonResponse({"error": "Course not found."}, status=404)

    if request.method == "GET":
        return JsonResponse(_serialize_course(course))

    if request.method == "DELETE":
        course.delete()
        return HttpResponse(status=204)

    payload, error = _parse_payload(request)
    if error:
        return error

    if "title" in payload:
        if not isinstance(payload["title"], str) or not payload["title"].strip():
            return JsonResponse({"error": "'title' must be a non-empty string."}, status=400)
        course.title = payload["title"].strip()
    if "description" in payload:
        if not isinstance(payload["description"], str):
            return JsonResponse({"error": "'description' must be a string."}, status=400)
        course.description = payload["description"]

    course.save()
    return JsonResponse(_serialize_course(course))
