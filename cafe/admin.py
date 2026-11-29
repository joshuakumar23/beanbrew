from django.contrib import admin

from . import models

for m in (models.Category, models.MenuItem, models.Supplier, models.Ingredient, models.Recipe,
          models.SupplierDocument, models.CustomerProfile, models.Order, models.OrderItem, models.Employee):
    admin.site.register(m)
