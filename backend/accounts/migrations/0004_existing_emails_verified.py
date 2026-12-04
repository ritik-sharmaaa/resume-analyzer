from django.db import migrations


def mark_verified(apps, schema_editor):
    # Accounts made before this change signed in with an email code, Google or
    # Apple, all of which prove the person owns the address.
    apps.get_model("accounts", "User").objects.update(email_verified=True)


class Migration(migrations.Migration):
    dependencies = [("accounts", "0003_profile_password_signin_history")]
    operations = [migrations.RunPython(mark_verified, migrations.RunPython.noop)]
