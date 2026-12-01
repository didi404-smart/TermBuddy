from django.db import models

# Create your models here.
from django.db import models

class AppSettings(models.Model):   # одна запись на всё приложение
    theme = models.CharField(max_length=10, default="light")    # light / dark / system
    accent = models.CharField(max_length=10, default="indigo")