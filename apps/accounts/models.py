from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models

from common.models import BaseModel
from common.validators import LATITUDE, LONGITUDE


class RoleCode(models.TextChoices):
    CUSTOMER = "customer", "Customer"
    PARTNER = "partner", "Laundry partner"
    RIDER = "rider", "Rider"
    ADMINISTRATOR = "administrator", "Administrator"
    SUPER_ADMINISTRATOR = "super_administrator", "Super administrator"


class UserManager(BaseUserManager):
    def create_user(self, phone, **fields):
        user = self.model(phone=phone, **fields)
        user.set_unusable_password()  # People sign in with a one-time code.
        user.save(using=self._db)
        user.grant_role(RoleCode.CUSTOMER)
        return user


class User(BaseModel, AbstractBaseUser):
    phone = models.CharField(max_length=16, unique=True)  # E.164, for example +233201234567
    full_name = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)

    objects = UserManager()

    USERNAME_FIELD = "phone"

    def __str__(self):
        return self.full_name or self.phone

    @property
    def role_codes(self):
        if not hasattr(self, "_role_codes"):
            self._role_codes = set(self.roles.values_list("code", flat=True))
        return self._role_codes

    def has_role(self, *codes):
        return not self.role_codes.isdisjoint(codes)

    def grant_role(self, code):
        Role.objects.get_or_create(user=self, code=code)
        self.__dict__.pop("_role_codes", None)

    def revoke_role(self, code):
        self.roles.filter(code=code).delete()
        self.__dict__.pop("_role_codes", None)


class Role(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="roles")
    code = models.CharField(max_length=32, choices=RoleCode.choices)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "code"], name="one_role_per_user")]

    def __str__(self):
        return f"{self.user} is {self.code}"


class Address(BaseModel):
    """A saved place where clothes are picked up or brought back."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField(max_length=60)
    phone = models.CharField(max_length=16)
    address = models.CharField(max_length=200)
    landmark = models.CharField(max_length=200)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, validators=LATITUDE)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, validators=LONGITUDE)

    class Meta:
        ordering = ["label"]
        verbose_name_plural = "addresses"

    def __str__(self):
        return self.label


class LoginCode(BaseModel):
    phone = models.CharField(max_length=16)
    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["phone", "-created_at"])]

    def __str__(self):
        return f"Login code for {self.phone}"
