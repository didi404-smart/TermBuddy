from django.urls import path

from . import views

urlpatterns = [
    path("", views.quiz_setup, name="quiz_setup"),
    path("question/", views.quiz_question, name="quiz_question"),
    path("check/", views.quiz_check, name="quiz_check"),
    path("next/", views.quiz_next, name="quiz_next"),
    path("finish/", views.quiz_finish, name="quiz_finish"),
    path("result/<int:pk>/", views.quiz_result, name="quiz_result"),
    path("review/", views.quiz_review, name="quiz_review"),
]
