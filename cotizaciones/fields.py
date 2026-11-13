from django.db import models

from .utils import cifrar, descifrar


class EncryptedCharField(models.CharField):
    def from_db_value(self, value, expression, connection):
        if value and value.startswith('gAAAA'):
            return descifrar(value)
        return value

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        if value and not value.startswith('gAAAA'):
            return cifrar(value)
        return value
