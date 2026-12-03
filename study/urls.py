from django.urls import path

from . import views

urlpatterns = [
    path("start/", views.study_start, name="study_start"),
    path("", views.study_card, name="study_card"),
    path("answer/", views.study_answer, name="study_answer"),
    path("finish/", views.study_finish, name="study_finish"),
    path("choose/", views.study_choose, name="study_choose"),
]
