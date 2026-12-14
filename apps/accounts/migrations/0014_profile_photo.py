"""Фото профиля: upload_to без папки, перенос старых файлов profiles/* в ID.формат.

Имя файла в media/ теперь — номер-ID пользователя с расширением формата
(например, ``51.jpg``), в БД хранится только это имя без пути.
"""
import os

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import migrations, models


def move_profile_photos(apps, schema_editor):
    """Переносит существующие фото из старого пути ``profiles/...`` в ``ID.ext``."""
    Profile = apps.get_model('accounts', 'Profile')
    alias = schema_editor.connection.alias
    storage = default_storage

    updates = []
    rows = (
        Profile.objects.using(alias)
        .exclude(photo='')
        .values_list('id', 'user_id', 'photo')
        .iterator()
    )
    for pk, user_id, photo in rows:
        old_name = (photo or '').strip()
        if not old_name:
            continue
        extension = os.path.splitext(old_name)[1].lower() or '.jpg'
        new_name = f'{user_id}{extension}'
        if old_name == new_name:
            continue

        if storage.exists(old_name):
            with storage.open(old_name, 'rb') as source:
                content = source.read()
            # Удаляем прежний файл с тем же именем, чтобы storage не добавил суффикс.
            if storage.exists(new_name):
                storage.delete(new_name)
            new_name = storage.save(new_name, ContentFile(content))
            storage.delete(old_name)
        updates.append((pk, new_name))

    for pk, new_name in updates:
        Profile.objects.using(alias).filter(pk=pk).update(photo=new_name)


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0013_profile_ids'),
    ]

    operations = [
        migrations.AlterField(
            model_name='profile',
            name='photo',
            field=models.ImageField(blank=True, upload_to='', verbose_name='фото'),
        ),
        migrations.RunPython(move_profile_photos, migrations.RunPython.noop),
    ]
