from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('catalogos', '0011_quitar_credito_proveedor'),
    ]

    operations = [
        migrations.DeleteModel(name='OpcionLista'),
    ]
