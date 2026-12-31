from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class UserType(models.TextChoices):
    INTERNAL = 'internal', 'Internal'
    EXTERNAL = 'external', 'External'


class UserQuerySet(models.QuerySet):
    def update(self, **kwargs):
        if 'user_type' in kwargs:
            raise ValidationError(
                'User type cannot be changed through queryset updates.'
            )
        return super().update(**kwargs)


class UserManager(DjangoUserManager):
    use_in_migrations = True

    def get_queryset(self):
        return UserQuerySet(self.model, using=self._db, hints=self._hints)

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('user_type', UserType.INTERNAL)
        if extra_fields['user_type'] != UserType.INTERNAL:
            raise ValueError('Superusers must be internal users.')
        return super().create_superuser(
            username,
            email=email,
            password=password,
            **extra_fields,
        )


class User(AbstractUser):
    user_type = models.CharField(
        max_length=8,
        choices=UserType.choices,
        default=UserType.EXTERNAL,
    )

    objects = UserManager()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(user_type__in=UserType.values),
                name='accounts_user_valid_user_type',
            ),
            models.CheckConstraint(
                condition=(
                    Q(user_type=UserType.INTERNAL)
                    | Q(is_staff=False, is_superuser=False)
                ),
                name='accounts_external_no_internal_flags',
            ),
        ]

    def clean(self):
        super().clean()
        stored_user_type = self._get_stored_user_type()
        if stored_user_type is not None and stored_user_type != self.user_type:
            raise ValidationError(
                {'user_type': 'A user type cannot be changed after creation.'}
            )
        if self.user_type == UserType.EXTERNAL:
            errors = {}
            if self.is_staff:
                errors['is_staff'] = 'External users cannot access Django Admin.'
            if self.is_superuser:
                errors['is_superuser'] = 'External users cannot be superusers.'
            if errors:
                raise ValidationError(errors)

    def save(self, *args, **kwargs):
        stored_user_type = self._get_stored_user_type()
        if stored_user_type is not None and stored_user_type != self.user_type:
            raise ValidationError(
                {'user_type': 'A user type cannot be changed after creation.'}
            )
        return super().save(*args, **kwargs)

    def _get_stored_user_type(self):
        if not self.pk:
            return None
        return (
            type(self).objects.filter(pk=self.pk)
            .values_list('user_type', flat=True)
            .first()
        )
