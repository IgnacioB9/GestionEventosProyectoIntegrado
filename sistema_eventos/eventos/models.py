from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import EmailValidator
from django.utils import timezone

class Usuario(AbstractUser):
    ROLES = (
        ('user', 'Usuario'),
        ('admin', 'Administrador'),
    )
    rol = models.CharField(max_length=10, choices=ROLES, default='user')
    email = models.EmailField(unique=True, validators=[EmailValidator()])
    fecha_registro = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        #si es staff, asignar rol admin
        if self.is_staff:
            self.rol = 'admin'
        super().save(*args, **kwargs)
    
    class Meta:
        db_table = 'usuarios'

class Evento(models.Model):
    ESTADOS = (
        ('activo', 'Activo'),
        ('cancelado', 'Cancelado'),
        ('finalizado', 'Finalizado'),
    )
    
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField()
    fecha_inicio = models.DateTimeField()
    fecha_fin = models.DateTimeField()
    ubicacion = models.CharField(max_length=200)
    capacidad_maxima = models.IntegerField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default='activo')
    creador = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='eventos_creados')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)
    recordatorio_enviado = models.BooleanField(default=False)
    confirmado = models.BooleanField(default=False)
    usuarios_asignados = models.ManyToManyField(Usuario, related_name='eventos_asignados', blank=True)
    
    class Meta:
        db_table = 'eventos'
        ordering = ['-fecha_inicio']
    
    def __str__(self):
        return self.titulo
    
    def puede_editarse(self):
        """Verifica si el evento aún puede editarse (4 días antes)"""
        from django.utils import timezone
        dias_antes = (self.fecha_inicio - timezone.now()).days
        return dias_antes >= 4
    
    def dias_hasta_evento(self):
        """Retorna los días que faltan para el evento"""
        from django.utils import timezone
        delta = self.fecha_inicio - timezone.now()
        return delta.days if delta.days >= 0 else 0

class Inscripcion(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE)
    evento = models.ForeignKey(Evento, on_delete=models.CASCADE)
    fecha_inscripcion = models.DateTimeField(auto_now_add=True)
    confirmado = models.BooleanField(default=False)
    invitado_por = models.ForeignKey(
            Usuario,
            null=True,
            blank=True,
            on_delete=models.SET_NULL,
            related_name='inscripciones_invitadas'
        )

    
    class Meta:
        db_table = 'inscripciones'
        unique_together = ('usuario', 'evento')


class Notificacion(models.Model):
    TIPOS = (
        ('creacion', 'Evento Creado'),
        ('modificacion', 'Evento Modificado'),
        ('recordatorio', 'Recordatorio'),
        ('confirmacion', 'Confirmación'),
    )
    
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='notificaciones')
    evento = models.ForeignKey(Evento, on_delete=models.CASCADE, related_name='notificaciones')
    tipo = models.CharField(max_length=20, choices=TIPOS)
    mensaje = models.TextField()
    leida = models.BooleanField(default=False)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'notificaciones'
        ordering = ['-fecha_creacion']


class HistorialEvento(models.Model):
    ACCIONES = (
        ('creacion', 'Creación'),
        ('modificacion', 'Modificación'),
        ('eliminacion', 'Eliminación'),
        ('duplicacion', 'Duplicación'),
    )
    
    evento_titulo = models.CharField(max_length=200)
    evento_id = models.IntegerField(null=True, blank=True)
    accion = models.CharField(max_length=20, choices=ACCIONES)
    usuario = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True)
    descripcion = models.TextField()
    fecha = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'historial_eventos'
        ordering = ['-fecha']
        
class InvitacionEvento(models.Model):
    ESTADOS = (
        ('pendiente', 'Pendiente'),
        ('aceptada', 'Aceptada'),
        ('rechazada', 'Rechazada'),
    )
    
    evento = models.ForeignKey(Evento, on_delete=models.CASCADE, related_name='invitaciones')
    invitado_por = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='invitaciones_realizadas')
    nombre_invitado = models.CharField(max_length=200)
    edad_invitado = models.IntegerField()
    correo_invitado = models.EmailField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    fecha_invitacion = models.DateTimeField(auto_now_add=True)
    usuario_creado = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True, related_name='creado_por_invitacion')
    
    class Meta:
        db_table = 'invitaciones_evento'
        unique_together = ('evento', 'correo_invitado')