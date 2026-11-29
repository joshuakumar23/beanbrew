from django.db import migrations


def create_groups(apps, schema_editor):
    """The two roles (Lab 5/7 idea): Admin and Customer."""
    Group = apps.get_model("auth", "Group")
    for name in ("Admin", "Customer"):
        Group.objects.get_or_create(name=name)


class Migration(migrations.Migration):

    dependencies = [
        ("cafe", "0001_initial"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [migrations.RunPython(create_groups, migrations.RunPython.noop)]
