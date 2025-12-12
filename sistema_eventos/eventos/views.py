from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Count
from .models import Usuario, Evento, Inscripcion, Notificacion, HistorialEvento, InvitacionEvento
from .forms import RegistroForm, LoginForm, EventoForm

def registro_view(request):
    """N°1: Registro de usuarios"""
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            usuario = form.save(commit=False)
            usuario.is_active = True  # ⭐ Activar automáticamente
            usuario.save()
            
            # Intentar enviar correo de confirmación (opcional)
            try:
                send_mail(
                    'Bienvenido a EventSystem',
                    f'Hola {usuario.username},\n\nGracias por registrarte. Tu cuenta ya está activa.',
                    settings.EMAIL_HOST_USER,
                    [usuario.email],
                    fail_silently=True,
                )
            except:
                pass  # No mostrar error si falla el email
            
            messages.success(request, 'Registro exitoso. Ya puedes iniciar sesión.')
            return redirect('login')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = RegistroForm()
    
    return render(request, 'registro.html', {'form': form})

def login_view(request):
    """N°2: Inicio de sesión"""
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            usuario = authenticate(request, username=username, password=password)
            
            if usuario is not None:
                login(request, usuario)
                messages.success(request, f'Bienvenido {usuario.username}')
                return redirect('panel_eventos')
            else:
                messages.error(request, 'Credenciales incorrectas.')
    else:
        form = LoginForm()
    
    return render(request, 'login.html', {'form': form})

@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'Has cerrado sesión.')
    return redirect('login')

@login_required
def panel_supervisor(request):
    """N°3: Panel supervisor (solo administradores)"""
    if request.user.rol != 'admin':
        messages.error(request, 'Solo administradores tienen acceso.')
        return redirect('panel_eventos')
    
    # Registrar acceso del administrador
    # (Aquí podrías crear un modelo de logs si es necesario)
    
    eventos = Evento.objects.annotate(
        total_inscritos=Count('inscripcion')
    ).select_related('creador')
    
    usuarios = Usuario.objects.all().order_by('-fecha_registro')
    
    estadisticas = {
        'total_eventos': Evento.objects.count(),
        'total_usuarios': Usuario.objects.count(),
        'eventos_activos': Evento.objects.filter(estado='activo').count(),
    }
    
    context = {
        'eventos': eventos,
        'usuarios': usuarios,
        'estadisticas': estadisticas,
    }
    
    return render(request, 'panel_supervisor.html', context)

@login_required
def crear_evento(request):
    """Creación de eventos (admin)"""
    if request.user.rol != 'admin':
        messages.error(request, 'Solo administradores pueden crear eventos.')
        return redirect('panel_eventos')
    
    if request.method == 'POST':
        form = EventoForm(request.POST)
        if form.is_valid():
            evento = form.save(commit=False)
            evento.creador = request.user
            evento.save()
            
            # Asignar usuarios seleccionados al evento
            usuarios_ids = request.POST.getlist('usuarios_asignados')
            if usuarios_ids:
                evento.usuarios_asignados.set(usuarios_ids)
            
            # Registrar en historial
            HistorialEvento.objects.create(
                evento_titulo=evento.titulo,
                evento_id=evento.id,
                accion='creacion',
                usuario=request.user,
                descripcion=f'Evento "{evento.titulo}" creado por {request.user.username}'
            )
            
            # Notificar a usuarios asignados
            usuarios_asignados = evento.usuarios_asignados.all()
            for usuario in usuarios_asignados:
                Notificacion.objects.create(
                    usuario=usuario,
                    evento=evento,
                    tipo='creacion',
                    mensaje=f'Has sido asignado al evento: {evento.titulo}'
                )
            
            messages.success(request, f'Evento "{evento.titulo}" creado y asignado a {usuarios_asignados.count()} usuarios.')
            return redirect('panel_supervisor')
    else:
        form = EventoForm()
    
    # Obtener todos los usuarios para asignar
    usuarios = Usuario.objects.filter(rol='user')
    
    context = {
        'form': form,
        'usuarios': usuarios
    }
    
    return render(request, 'crear_evento.html', context)

@login_required
def editar_evento(request, evento_id):
    """Edición de eventos (admin)"""
    if request.user.rol != 'admin':
        messages.error(request, 'Solo administradores pueden editar eventos.')
        return redirect('panel_eventos')
    
    evento = get_object_or_404(Evento, id=evento_id)
    
    # Verificar si aún puede editarse (4 días antes)
    if not evento.puede_editarse():
        messages.error(request, 'No se puede editar el evento. Faltan menos de 4 días para su inicio.')
        return redirect('panel_supervisor')
    
    if request.method == 'POST':
        form = EventoForm(request.POST, instance=evento)
        if form.is_valid():
            evento_actualizado = form.save()
            
            # Actualizar usuarios asignados
            usuarios_ids = request.POST.getlist('usuarios_asignados')
            if usuarios_ids:
                evento_actualizado.usuarios_asignados.set(usuarios_ids)
            
            # Registrar en historial
            HistorialEvento.objects.create(
                evento_titulo=evento.titulo,
                evento_id=evento.id,
                accion='modificacion',
                usuario=request.user,
                descripcion=f'Evento "{evento.titulo}" modificado por {request.user.username}'
            )
            
            # Notificar a usuarios inscritos
            inscritos = evento.inscripcion_set.all()
            for inscripcion in inscritos:
                Notificacion.objects.create(
                    usuario=inscripcion.usuario,
                    evento=evento,
                    tipo='modificacion',
                    mensaje=f'El evento "{evento.titulo}" ha sido actualizado. Revisa los cambios.'
                )
            
            messages.success(request, f'Evento "{evento.titulo}" actualizado.')
            return redirect('panel_supervisor')
    else:
        form = EventoForm(instance=evento)
    
    # Obtener todos los usuarios y los ya asignados
    usuarios = Usuario.objects.filter(rol='user')
    usuarios_asignados_ids = evento.usuarios_asignados.values_list('id', flat=True)
    
    return render(request, 'editar_evento.html', {
        'form': form, 
        'evento': evento,
        'usuarios': usuarios,
        'usuarios_asignados_ids': list(usuarios_asignados_ids)
    })

@login_required
def eliminar_evento(request, evento_id):
    """Eliminación de eventos (admin)"""
    if request.user.rol != 'admin':
        messages.error(request, 'Solo administradores pueden eliminar eventos.')
        return redirect('panel_eventos')
    
    evento = get_object_or_404(Evento, id=evento_id)
    
    # Verificar si aún puede eliminarse (4 días antes)
    if not evento.puede_editarse():
        messages.error(request, 'No se puede eliminar el evento. Faltan menos de 4 días para su inicio.')
        return redirect('panel_supervisor')
    
    titulo = evento.titulo
    
    # Registrar en historial antes de eliminar
    HistorialEvento.objects.create(
        evento_titulo=titulo,
        evento_id=evento.id,
        accion='eliminacion',
        usuario=request.user,
        descripcion=f'Evento "{titulo}" eliminado por {request.user.username}'
    )
    
    # Notificar a usuarios inscritos antes de eliminar
    inscritos = evento.inscripcion_set.all()
    for inscripcion in inscritos:
        Notificacion.objects.create(
            usuario=inscripcion.usuario,
            evento=evento,
            tipo='modificacion',
            mensaje=f'El evento "{titulo}" ha sido cancelado.'
        )
    
    evento.delete()
    messages.success(request, f'Evento "{titulo}" eliminado.')
    return redirect('panel_supervisor')

@login_required
def panel_eventos(request):

    # SUPERADMIN O SUPERVISOR → ve TODOS los eventos sin filtros
    if request.user.rol in ['admin', 'supervisor'] or request.user.is_staff:
        eventos = Evento.objects.all().order_by('fecha_inicio')


    else:
        # 1) Eventos asignados al usuario
        eventos_asignados = Evento.objects.filter(
            usuarios_asignados=request.user
        )

        # 2) Eventos públicos (sin asignaciones)
        eventos_publicos = Evento.objects.filter(
            usuarios_asignados__isnull=True
        )

        eventos = (eventos_asignados | eventos_publicos).distinct()

    # Eventos donde el usuario está inscrito
    mis_eventos = Inscripcion.objects.filter(
        usuario=request.user
    ).values_list('evento_id', flat=True)

    return render(request, "panel_eventos.html", {
        'eventos': eventos,
        'mis_eventos': list(mis_eventos)
    })



@login_required
def inscribir_evento(request, evento_id):
    """Inscripción a eventos"""
    evento = get_object_or_404(Evento, id=evento_id)
    
    if Inscripcion.objects.filter(usuario=request.user, evento=evento).exists():
        messages.warning(request, 'Ya estás inscrito en este evento.')
    else:
        Inscripcion.objects.create(usuario=request.user, evento=evento)
        messages.success(request, f'Te has inscrito en "{evento.titulo}".')
    
    return redirect('panel_eventos')


@login_required
def duplicar_evento(request, evento_id):
    """Duplicar un evento (admin)"""
    if request.user.rol != 'admin':
        messages.error(request, 'Solo administradores pueden duplicar eventos.')
        return redirect('panel_eventos')
    
    evento_original = get_object_or_404(Evento, id=evento_id)
    
    # Crear copia del evento
    evento_duplicado = Evento.objects.create(
        titulo=f"{evento_original.titulo} (Copia)",
        descripcion=evento_original.descripcion,
        fecha_inicio=evento_original.fecha_inicio,
        fecha_fin=evento_original.fecha_fin,
        ubicacion=evento_original.ubicacion,
        capacidad_maxima=evento_original.capacidad_maxima,
        estado='activo',
        creador=request.user
    )
    
    # Registrar en historial
    HistorialEvento.objects.create(
        evento_titulo=evento_duplicado.titulo,
        evento_id=evento_duplicado.id,
        accion='duplicacion',
        usuario=request.user,
        descripcion=f'Evento "{evento_duplicado.titulo}" duplicado desde "{evento_original.titulo}"'
    )
    
    messages.success(request, f'Evento "{evento_original.titulo}" duplicado exitosamente.')
    return redirect('editar_evento', evento_id=evento_duplicado.id)


@login_required
def ver_calendario(request):
    """Ver calendario de eventos del usuario"""
    # Obtener eventos donde el usuario está inscrito
    inscripciones = Inscripcion.objects.filter(usuario=request.user).select_related('evento')
    eventos = [i.evento for i in inscripciones]
    
    # Crear datos para el calendario (formato JSON)
    eventos_calendario = []
    for evento in eventos:
        eventos_calendario.append({
            'title': evento.titulo,
            'start': evento.fecha_inicio.isoformat(),
            'end': evento.fecha_fin.isoformat(),
            'url': f'/eventos/{evento.id}/detalle/',
            'color': '#4e73df' if evento.estado == 'activo' else '#858796'
        })
    
    context = {
        'eventos': eventos,
        'eventos_json': eventos_calendario
    }
    
    return render(request, 'calendario.html', context)


@login_required
def enviar_recordatorio(request, evento_id):
    """Enviar recordatorio del evento (admin)"""
    if request.user.rol != 'admin':
        messages.error(request, 'Solo administradores pueden enviar recordatorios.')
        return redirect('panel_eventos')
    
    evento = get_object_or_404(Evento, id=evento_id)
    
    if evento.recordatorio_enviado:
        messages.warning(request, 'Ya se envió un recordatorio para este evento.')
        return redirect('panel_supervisor')
    
    # Obtener usuarios inscritos
    inscritos = Inscripcion.objects.filter(evento=evento).select_related('usuario')
    
    for inscripcion in inscritos:
        # Crear notificación
        Notificacion.objects.create(
            usuario=inscripcion.usuario,
            evento=evento,
            tipo='recordatorio',
            mensaje=f'Recordatorio: El evento "{evento.titulo}" será el {evento.fecha_inicio.strftime("%d/%m/%Y a las %H:%M")}'
        )
        
        # Enviar email
        try:
            send_mail(
                f'Recordatorio: {evento.titulo}',
                f'Hola {inscripcion.usuario.username},\n\nEste es un recordatorio de que estás inscrito en el evento "{evento.titulo}".\n\nFecha: {evento.fecha_inicio.strftime("%d/%m/%Y")}\nHora: {evento.fecha_inicio.strftime("%H:%M")}\nUbicación: {evento.ubicacion}\n\n¡Te esperamos!',
                settings.EMAIL_HOST_USER,
                [inscripcion.usuario.email],
                fail_silently=True,
            )
        except:
            pass
    
    # Marcar recordatorio como enviado
    evento.recordatorio_enviado = True
    evento.save()
    
    messages.success(request, f'Recordatorio enviado a {inscritos.count()} usuarios.')
    return redirect('panel_supervisor')


@login_required
def confirmar_asistencia(request, evento_id):
    """Confirmar asistencia a un evento"""
    inscripcion = get_object_or_404(Inscripcion, evento_id=evento_id, usuario=request.user)
    
    inscripcion.confirmado = True
    inscripcion.save()
    
    messages.success(request, f'Asistencia confirmada para "{inscripcion.evento.titulo}".')
    return redirect('mis_inscripciones')


@login_required
def mis_inscripciones(request):
    """Ver mis eventos inscritos"""
    inscripciones = Inscripcion.objects.filter(usuario=request.user).select_related('evento').order_by('-fecha_inscripcion')
    
    context = {
        'inscripciones': inscripciones
    }
    
    return render(request, 'mis_inscripciones.html', context)


@login_required
def notificaciones(request):
    """Ver notificaciones del usuario"""
    notificaciones = Notificacion.objects.filter(usuario=request.user).select_related('evento')
    
    # Marcar como leídas
    notificaciones.update(leida=True)
    
    context = {
        'notificaciones': notificaciones
    }
    
    return render(request, 'notificaciones.html', context)


@login_required
def historial_eventos(request):
    """Ver historial de eventos (admin)"""
    if request.user.rol != 'admin':
        messages.error(request, 'Solo administradores pueden ver el historial.')
        return redirect('panel_eventos')
    
    historial = HistorialEvento.objects.all()
    
    context = {
        'historial': historial
    }
    
    return render(request, 'historial.html', context)


@login_required
def invitar_usuario(request, evento_id):
    """Invitar a alguien a un evento"""
    evento = get_object_or_404(Evento, id=evento_id)
    
    # Verificar que el usuario esté inscrito en el evento o sea admin
    if request.user.rol != 'admin' and not Inscripcion.objects.filter(usuario=request.user, evento=evento).exists():
        messages.error(request, 'Debes estar inscrito en el evento para invitar a otros.')
        return redirect('panel_eventos')
    
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        edad = request.POST.get('edad')
        correo = request.POST.get('correo')
        
        # Verificar si ya existe una invitación para este correo en este evento
        if InvitacionEvento.objects.filter(evento=evento, correo_invitado=correo).exists():
            messages.warning(request, 'Ya existe una invitación para este correo en este evento.')
            return redirect('detalle_evento', evento_id=evento_id)
        
        # Crear invitación
        invitacion = InvitacionEvento.objects.create(
            evento=evento,
            invitado_por=request.user,
            nombre_invitado=nombre,
            edad_invitado=edad,
            correo_invitado=correo,
            estado='pendiente'
        )
        
        # Enviar correo de invitación
        try:
            send_mail(
                f'Invitación al evento: {evento.titulo}',
                f'Hola {nombre},\n\n{request.user.username} te ha invitado al evento "{evento.titulo}".\n\nFecha: {evento.fecha_inicio.strftime("%d/%m/%Y")}\nHora: {evento.fecha_inicio.strftime("%H:%M")}\nUbicación: {evento.ubicacion}\n\nPara confirmar tu asistencia, por favor accede al siguiente enlace y crea tu cuenta:\n\nhttp://127.0.0.1:8000/registro/\n\n¡Te esperamos!',
                settings.EMAIL_HOST_USER,
                [correo],
                fail_silently=True,
            )
            messages.success(request, f'Invitación enviada a {nombre} ({correo}).')
        except:
            messages.warning(request, f'Invitación creada, pero no se pudo enviar el correo.')
        
        return redirect('detalle_evento', evento_id=evento_id)
    
    context = {
        'evento': evento
    }
    
    return render(request, 'invitar_usuario.html', context)


@login_required
def detalle_evento(request, evento_id):
    """Ver detalles del evento e invitaciones"""
    evento = get_object_or_404(Evento, id=evento_id)
    
    # Verificar que el usuario tenga acceso
    if request.user.rol != 'admin' and request.user not in evento.usuarios_asignados.all():
        messages.error(request, 'No tienes acceso a este evento.')
        return redirect('panel_eventos')
    
    inscripciones = Inscripcion.objects.filter(evento=evento).select_related('usuario', 'invitado_por')
    invitaciones = InvitacionEvento.objects.filter(evento=evento).select_related('invitado_por')
    esta_inscrito = Inscripcion.objects.filter(evento=evento, usuario=request.user).exists()
    
    context = {
        'evento': evento,
        'inscripciones': inscripciones,
        'invitaciones': invitaciones,
        'esta_inscrito': esta_inscrito,
    }
    
    return render(request, 'detalle_evento.html', context)


def responder_invitacion(request, invitacion_id):
    """Responder a una invitación"""
    invitacion = get_object_or_404(InvitacionEvento, id=invitacion_id)
    
    if request.method == 'POST':
        respuesta = request.POST.get('respuesta')
        
        if respuesta == 'aceptar':
            invitacion.estado = 'aceptada'
            messages.success(request, f'Has aceptado la invitación al evento "{invitacion.evento.titulo}". Por favor, regístrate para completar tu inscripción.')
        elif respuesta == 'rechazar':
            invitacion.estado = 'rechazada'
            messages.info(request, f'Has rechazado la invitación al evento "{invitacion.evento.titulo}".')
        else:
            messages.error(request, 'Respuesta inválida.')
            return redirect('login')
        
        invitacion.save()
        return redirect('login')
    
    context = {
        'invitacion': invitacion
    }
    
    return render(request, 'responder_invitacion.html', context)

@login_required
def enviar_recordatorios_invitaciones(request):
    """Enviar recordatorios a invitados pendientes (admin)"""
    if request.user.rol != 'admin':
        messages.error(request, 'Solo administradores pueden enviar recordatorios a invitados.')
        return redirect('panel_eventos')
    
    invitaciones_pendientes = InvitacionEvento.objects.filter(estado='pendiente')
    
    for invitacion in invitaciones_pendientes:
        # Enviar correo de recordatorio
        try:
            send_mail(
                f'Recordatorio de invitación al evento: {invitacion.evento.titulo}',
                f'Hola {invitacion.nombre_invitado},\n\nTe recordamos que has sido invitado al evento "{invitacion.evento.titulo}".\n\nFecha: {invitacion.evento.fecha_inicio.strftime("%d/%m/%Y")}\nHora: {invitacion.evento.fecha_inicio.strftime("%H:%M")}\nUbicación: {invitacion.evento.ubicacion}\n\nPor favor, responde a la invitación.\n\n¡Te esperamos!',
                settings.EMAIL_HOST_USER,
                [invitacion.correo_invitado],
                fail_silently=True,
            )
        except:
            pass
    
    messages.success(request, f'Se han enviado recordatorios a {invitaciones_pendientes.count()} invitados pendientes.')
    return redirect('panel_supervisor')





