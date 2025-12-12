from django.urls import path
from . import views

urlpatterns = [
    # Autenticación
    path('', views.login_view, name='login'),
    path('registro/', views.registro_view, name='registro'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Panel Supervisor (Admin)
    path('panel-supervisor/', views.panel_supervisor, name='panel_supervisor'),
    
    # Gestión de eventos (Admin)
    path('eventos/crear/', views.crear_evento, name='crear_evento'),
    path('eventos/<int:evento_id>/editar/', views.editar_evento, name='editar_evento'),
    path('eventos/<int:evento_id>/eliminar/', views.eliminar_evento, name='eliminar_evento'),
    path('eventos/<int:evento_id>/duplicar/', views.duplicar_evento, name='duplicar_evento'),
    path('eventos/<int:evento_id>/recordatorio/', views.enviar_recordatorio, name='enviar_recordatorio'),
    
    # Panel de eventos (Usuario)
    path('eventos/', views.panel_eventos, name='panel_eventos'),
    path('eventos/<int:evento_id>/inscribir/', views.inscribir_evento, name='inscribir_evento'),
    path('eventos/<int:evento_id>/confirmar/', views.confirmar_asistencia, name='confirmar_asistencia'),
    path('eventos/<int:evento_id>/', views.detalle_evento, name='detalle_evento'),
    path('eventos/<int:evento_id>/invitar/', views.invitar_usuario, name='invitar_usuario'),
    path('invitaciones/<int:invitacion_id>/responder/', views.responder_invitacion, name='responder_invitacion'),
    path('eventos/invitaciones/enviar-recordatorios/', views.enviar_recordatorios_invitaciones, name='enviar_recordatorios_invitaciones'),

    
    
    # Usuario - Mis eventos y notificaciones
    path('mis-inscripciones/', views.mis_inscripciones, name='mis_inscripciones'),
    path('calendario/', views.ver_calendario, name='ver_calendario'),
    path('notificaciones/', views.notificaciones, name='notificaciones'),
    
    # Historial (Admin)
    path('historial/', views.historial_eventos, name='historial_eventos'),
]