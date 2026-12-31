from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class CustomerContactQuerySet(models.QuerySet):
    def update(self, **kwargs):
        if 'user' in kwargs or 'user_id' in kwargs:
            raise ValidationError(
                'Contact users cannot be reassigned through queryset updates.'
            )
        return super().update(**kwargs)

    def bulk_create(self, objs, **kwargs):
        objects = list(objs)
        for contact in objects:
            contact.full_clean()
        return super().bulk_create(objects, **kwargs)

    def bulk_update(self, objs, fields, batch_size=None):
        if 'user' in fields:
            raise ValidationError(
                'Contact users cannot be reassigned through bulk updates.'
            )
        objects = list(objs)
        for contact in objects:
            contact.full_clean()
        return super().bulk_update(objects, fields, batch_size=batch_size)


class Customer(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    is_archived = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class CustomerContact(models.Model):
    objects = CustomerContactQuerySet.as_manager()

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='contacts',
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='customer_contact',
    )

    def clean(self):
        super().clean()
        if self.user_id and self.user.user_type != 'external':
            raise ValidationError(
                {'user': 'A customer contact must be an external user.'}
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.user} - {self.customer}'
