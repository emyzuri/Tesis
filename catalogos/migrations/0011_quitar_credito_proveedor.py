from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('catalogos', '0010_etiquetas_estrellas'),
    ]

    operations = [
        migrations.RemoveField(model_name='proveedor', name='credito'),
    ]
