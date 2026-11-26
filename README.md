# Управление курсами на Django

Небольшой JSON API использует стандартные Django permissions для операций с курсами. Пользователь должен войти в систему и иметь соответствующее разрешение; иначе API вернет `403 Forbidden`.

## Запуск

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

При миграции автоматически создаются группы и permissions:

| Группа | Разрешения |
| --- | --- |
| `Students` | Просмотр курсов |
| `Teachers` | Просмотр, добавление и изменение курсов |
| `Administrators` | Все стандартные разрешения Course |

Назначайте существующих пользователей в группы через `/admin/` → **Authentication and Authorization** → **Users**. Django проверяет permissions группы через `user.has_perm()` автоматически.

## API

Все ответы и запросы используют JSON. Требуется активная сессия пользователя.

| Метод | Путь | Permission |
| --- | --- | --- |
| `GET` | `/api/courses/` | `courses.view_course` |
| `POST` | `/api/courses/` | `courses.add_course` |
| `GET` | `/api/courses/<id>/` | `courses.view_course` |
| `PUT`, `PATCH` | `/api/courses/<id>/` | `courses.change_course` |
| `DELETE` | `/api/courses/<id>/` | `courses.delete_course` |

Пример создания курса:

```json
{"title": "Django basics", "description": "Introduction to Django"}
```

## Проверки

```powershell
python manage.py test courses
```
