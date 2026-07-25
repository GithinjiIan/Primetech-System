
#!/usr/bin/env bash
set -o errexit


python manage.py collectstatic --no-input
celery -A primetech worker --loglevel=info

# Create superuser non-interactively (only if it doesn't exist)
python -c "
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'primetech.settings')
django.setup()
from django.contrib.auth import get_user_model
User = get_user_model()
username = os.environ.get('DJANGO_SUPERUSER_USERNAME', 'admin')
email = os.environ.get('DJANGO_SUPERUSER_EMAIL', 'iangithinji22@gmail.com')
password = os.environ.get('DJANGO_SUPERUSER_PASSWORD', 'Changeme123')
if not User.objects.filter(username=username).exists():
    User.objects.create_superuser(username=username, email=email, password=password)
    print(f'Superuser {username} created.')
else:
    print(f'Superuser {username} already exists.')
"
