from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.customers.models import Customer


class ProjectStatus(models.TextChoices):
    ACTIVE = 'active', 'Active'
    COMPLETED = 'completed', 'Completed'
    CANCELLED = 'cancelled', 'Cancelled'


class ProjectQuerySet(models.QuerySet):
    def update(self, **kwargs):
        if 'status' in kwargs:
            raise ValidationError(
                'Project status must be changed through a validated transition.'
            )
        return super().update(**kwargs)

    def bulk_update(self, objs, fields, batch_size=None):
        if 'status' in fields:
            raise ValidationError(
                'Project status must be changed through a validated transition.'
            )
        return super().bulk_update(objs, fields, batch_size=batch_size)

    def bulk_create(self, objs, **kwargs):
        objects = list(objs)
        for project in objects:
            project.full_clean()
        return super().bulk_create(objects, **kwargs)


class Project(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='projects',
    )
    status = models.CharField(
        max_length=9,
        choices=ProjectStatus.choices,
        default=ProjectStatus.ACTIVE,
    )
    is_archived = models.BooleanField(default=False)

    objects = ProjectQuerySet.as_manager()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=ProjectStatus.values),
                name='projects_project_valid_status',
            ),
        ]

    def clean(self):
        super().clean()
        self._validate_status_transition()

    def save(self, *args, **kwargs):
        self._validate_status_transition()
        return super().save(*args, **kwargs)

    def _validate_status_transition(self):
        previous_status = self._get_stored_status()
        if self.status not in ProjectStatus.values:
            raise ValidationError({'status': 'Select a valid project status.'})
        if previous_status is None:
            if self.status != ProjectStatus.ACTIVE:
                raise ValidationError(
                    {'status': 'Projects must be created as active.'}
                )
            return

        if previous_status == self.status:
            return
        if (
            previous_status != ProjectStatus.ACTIVE
            or self.status
            not in (ProjectStatus.COMPLETED, ProjectStatus.CANCELLED)
        ):
            raise ValidationError(
                {
                    'status': (
                        'Only active projects can transition to completed or '
                        'cancelled.'
                    )
                }
            )

    def _get_stored_status(self):
        if not self.pk:
            return None
        return (
            type(self).objects.filter(pk=self.pk)
            .values_list('status', flat=True)
            .first()
        )

    def __str__(self):
        return self.name
