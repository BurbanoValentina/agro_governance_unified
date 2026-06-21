from django.urls import path

from . import views

app_name = "governance"

urlpatterns = [
    path("", views.upload_view, name="upload"),
    path("analisis/", views.analysis_live_view, name="analysis_live"),
    path("analyze-stream/", views.analyze_stream_view, name="analyze_stream"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("batch/<int:batch_id>/", views.batch_overview_view, name="batch_overview"),
    path("batch/<int:batch_id>/analitica/", views.batch_analytics_view, name="batch_analytics"),
    path("batch/<int:batch_id>/registros/", views.batch_records_view, name="batch_records"),
    path("audit/verify/", views.audit_verify_view, name="audit_verify"),
]
