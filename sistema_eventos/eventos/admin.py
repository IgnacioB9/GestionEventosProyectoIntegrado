
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario, Evento, Inscripcion

@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ['username', 'email', 'rol', 'fecha_registro', 'is_active']
    list_filter = ['rol', 'fecha_registro', 'is_active']
    search_fields = ['username', 'email']
    fieldsets = UserAdmin.fieldsets + (
        ('Información adicional', {'fields': ('rol',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Información adicional', {'fields': ('rol', 'email')}),
    )

@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = ['titulo', 'fecha_inicio', 'ubicacion', 'capacidad_maxima', 'estado', 'creador']
    list_filter = ['estado', 'fecha_inicio']
    search_fields = ['titulo', 'descripcion', 'ubicacion']
    date_hierarchy = 'fecha_inicio'
    readonly_fields = ['fecha_creacion', 'fecha_modificacion']

@admin.register(Inscripcion)
class InscripcionAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'evento', 'fecha_inscripcion']
    list_filter = ['fecha_inscripcion']
    search_fields = ['usuario__username', 'evento__titulo']
    readonly_fields = ['fecha_inscripcion']
