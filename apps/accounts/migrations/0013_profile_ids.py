"""ID профиля равен ID пользователя: выравниваем ``accounts_profile.id``.

У старых профилей ``accounts_profile.id`` разошёлся с ``auth_user.id``.
Переставляем первичные ключи в два шага, чтобы не было коллизий: сначала
все «несовпадающие» профили получают временный id (старый + OFFSET), затем —
id пользователя. Через-таблица ``accounts_profile_roles`` обновляется вместе
с профилем; FK в SQLite объявлены DEFERRABLE INITIALLY DEFERRED, поэтому
внутри транзакции промежуточное состояние допустимо.
"""
from django.db import migrations


def align_profile_ids(apps, schema_editor):
    """Переставляет ``Profile.id`` на ``user_id`` и чинит через-таблицу ролей."""
    Profile = apps.get_model('accounts', 'Profile')
    through = Profile.roles.through
    alias = schema_editor.connection.alias

    profiles = list(Profile.objects.using(alias).values_list('id', 'user_id'))
    mismatched = [(pk, user_id) for pk, user_id in profiles if pk != user_id]
    if not mismatched:
        return

    max_id = max(max(pk for pk, _ in profiles), max(uid for _, uid in profiles))
    offset = max_id + 100000

    # Шаг 1: временные id — освобождаем старые значения, чтобы во втором
    # шаге не столкнуться с профилем, чей id уже равен чужому user_id.
    for old_id, user_id in mismatched:
        temp_id = old_id + offset
        Profile.objects.using(alias).filter(id=old_id).update(id=temp_id)
        through.objects.using(alias).filter(profile_id=old_id).update(profile_id=temp_id)

    # Шаг 2: окончательные id = user_id.
    for old_id, user_id in mismatched:
        temp_id = old_id + offset
        Profile.objects.using(alias).filter(id=temp_id).update(id=user_id)
        through.objects.using(alias).filter(profile_id=temp_id).update(profile_id=user_id)

    # Счётчик автоинкремента не должен отставать от новых id.
    vendor = schema_editor.connection.vendor
    if vendor == 'sqlite':
        schema_editor.execute(
            "UPDATE sqlite_sequence SET seq = (SELECT MAX(id) FROM accounts_profile) "
            "WHERE name = 'accounts_profile'"
        )
    elif vendor == 'postgresql':
        schema_editor.execute(
            "SELECT setval(pg_get_serial_sequence('accounts_profile', 'id'), "
            "COALESCE((SELECT MAX(id) FROM accounts_profile), 1), true)"
        )


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0012_profile_roles'),
    ]

    operations = [
        migrations.RunPython(align_profile_ids, migrations.RunPython.noop),
    ]
