from django.urls import path
from evaluation.views import index , upload_file , model_check_view , hyperparameter_check_view , syntax_check_view 
from . import views

#app_name = "evaluation"
urlpatterns = [
    path("", index, name="index"),
    path("upload/", upload_file, name="upload_file"),
    path("syntax_check/", syntax_check_view, name="syntax_check"),
    path("model_check/", model_check_view, name="model_check"),
    path("hyperparameter_check/", hyperparameter_check_view, name="hyperparameter_check"),
    path("submit/", views.submit_project, name="project_submit"),
    path("submit/success/", views.submission_success, name="submission_success"),
    path("assign-trainers/", views.assign_trainers_view, name="assign_trainers"),
    path("assigned-projects/", views.trainer_assigned_projects, name="trainer_assigned_projects"),
    path("edit-review/<int:submission_id>/", views.edit_review, name="edit_review"),
]

