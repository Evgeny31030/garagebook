from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Max
from django.utils import timezone


def latest_vehicle_year():
    return timezone.localdate().year + 1


class Vehicle(models.Model):
    make = models.CharField(max_length=100)
    model = models.CharField(max_length=100)
    year = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1886),
            MaxValueValidator(latest_vehicle_year),
        ]
    )
    current_mileage = models.PositiveIntegerField(default=0)

    def clean_fields(self, exclude=None):
        # A ModelForm may already have rejected a field. Do not validate its
        # stale instance value or add a second error for it.
        excluded = set(exclude or ())
        errors = {}
        try:
            super().clean_fields(exclude=excluded)
        except ValidationError as exc:
            errors.update(exc.error_dict)

        if (
            self.pk is not None
            and "current_mileage" not in excluded
            and "current_mileage" not in errors
            and self.current_mileage is not None
        ):
            highest = self.maintenance_records.filter(
                status=MaintenanceRecord.Status.COMPLETED
            ).aggregate(highest=Max("mileage"))["highest"]
            if highest is not None and self.current_mileage < highest:
                errors["current_mileage"] = ValidationError(
                    "Current mileage cannot be below the highest recorded completed "
                    "service mileage (%(highest)s km).",
                    code="below_completed_service_mileage",
                    params={"highest": highest},
                )
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.year} {self.make} {self.model}"


class MaintenanceRecord(models.Model):
    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"
        PLANNED = "planned", "Planned"

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="maintenance_records",
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.COMPLETED
    )
    # Planned records can have an unknown target date, mileage and estimated cost.
    # For completed records these are the actual date, mileage and cost.
    date = models.DateField(null=True, blank=True)
    service_type = models.CharField(max_length=100)
    mileage = models.PositiveIntegerField(
        null=True, blank=True, validators=[MinValueValidator(0)]
    )
    cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cost__gte=0),
                name="maintenance_cost_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(mileage__gte=0),
                name="maintenance_mileage_nonnegative",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status="planned")
                    | models.Q(
                        status="completed",
                        date__isnull=False,
                        mileage__isnull=False,
                        cost__isnull=False,
                    )
                ),
                name="maintenance_status_required_fields",
            ),
        ]

    def clean_fields(self, exclude=None):
        # ModelForm excludes fields that failed form validation (including
        # missing required values). Respect that exclusion instead of issuing
        # an additional misleading error from model.clean(). Full model
        # validation still enforces these rules when called without exclusions.
        excluded = set(exclude or ())
        errors = {}
        try:
            super().clean_fields(exclude=excluded)
        except ValidationError as exc:
            errors.update(exc.error_dict)
        skipped = excluded | errors.keys()

        if self.status == self.Status.PLANNED:
            # Unknown targets are valid; known targets cannot be behind today
            # or the current odometer when a plan is created or edited.
            if (
                "date" not in skipped
                and self.date is not None
                and self.date < timezone.localdate()
            ):
                errors["date"] = "Planned service date cannot be in the past."
            if (
                "mileage" not in skipped
                and self.mileage is not None
                and self.vehicle_id
                and self.mileage < self.vehicle.current_mileage
            ):
                errors["mileage"] = (
                    "Target mileage cannot be below the vehicle's current mileage "
                    f"({self.vehicle.current_mileage} km)."
                )
        elif self.status == self.Status.COMPLETED:
            if "date" not in skipped:
                if self.date is None:
                    errors["date"] = "Completed services require an actual date."
                elif self.date > timezone.localdate():
                    errors["date"] = "Service date cannot be in the future."

            if "mileage" not in skipped:
                if self.mileage is None:
                    errors["mileage"] = "Completed services require the actual mileage."
                elif self.vehicle_id and self.mileage > self.vehicle.current_mileage:
                    errors["mileage"] = (
                        "Service mileage cannot exceed the vehicle's current mileage "
                        f"({self.vehicle.current_mileage} km). Update the vehicle first."
                    )

            if "cost" not in skipped and self.cost is None:
                errors["cost"] = "Completed services require the actual cost (0 is allowed)."

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.service_type} for {self.vehicle} ({self.get_status_display()})"
