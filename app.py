from flask import Flask, render_template, request, redirect, url_for, session, abort, send_from_directory, jsonify, Response
from authlib.integrations.flask_client import OAuth

import re
import json
from sqlalchemy import create_engine, Column, Integer, String, or_, func
from sqlalchemy.orm import declarative_base, sessionmaker
from contextlib import contextmanager
from werkzeug.security import check_password_hash
from passlib.hash import pbkdf2_sha256
from datetime import datetime
from dotenv import load_dotenv
import os
import csv  
import io
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


# Cargar variables de entorno desde .env
load_dotenv()


app = Flask(__name__)
# secret key para sesiones (dev)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', os.urandom(24))

# --- OAuth Setup ---
oauth = OAuth(app)
google = oauth.register(
    name='google',
    client_id=os.environ.get('GOOGLE_CLIENT_ID'),
    client_secret=os.environ.get('GOOGLE_CLIENT_SECRET'),
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)


# --- SQLAlchemy setup (SQLite forms.db) ---
BASE_DIR = os.path.dirname(__file__).replace('\\', '/')
DB_FILE = os.path.join(BASE_DIR, 'forms.db').replace('\\', '/')
FORMS_DIR = os.environ.get('FORMS_DIR', os.path.join(BASE_DIR, 'formularios')).replace('\\', '/')
engine = create_engine(f"sqlite:///{DB_FILE}", echo=False, future=True)
Base = declarative_base()
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Usuario(Base):
    """Mapea la tabla `Usuario` del esquema SQL proporcionado.
    Columnas: ID, nombre, contraseña, admin, apellidos, correo, c_postal
    """
    __tablename__ = 'Usuario'
    ID = Column('ID', Integer, primary_key=True)
    nombre = Column('nombre', String(50), nullable=False)
    # la columna se llama 'contraseña' en la base original; mapearla a password_hash
    password_hash = Column('contraseña', String(255), nullable=False)
    admin = Column('admin', Integer, nullable=False, default=0)
    apellidos = Column('apellidos', String(100), nullable=True)
    correo = Column('correo', String(320), nullable=True)
    c_postal = Column('c_postal', Integer, nullable=True)


class Formulario(Base):
    __tablename__ = 'Formularios'
    ID = Column('ID', Integer, primary_key=True)
    user_id = Column('user_id', Integer, nullable=False)
    nombre = Column('nombre', String(100), nullable=False)
    fecha_creado = Column('fecha_creado', String, nullable=True)
    fecha_mod = Column('fecha_mod', String, nullable=True)
    ruta_form = Column('ruta_form', String, nullable=False)
    visible = Column('visible', Integer, nullable=True, default=1)


class Respuesta(Base):
    __tablename__ = 'Respuestas'
    ID = Column('ID', Integer, primary_key=True)
    user_id = Column('user_id', Integer, nullable=False)
    form_id = Column('form_id', Integer, nullable=False)
    fecha_envio = Column('fecha_envio', String, nullable=True)
    ruta_respuesta = Column('ruta_respuesta', String, nullable=False)


class TipoPregunta(Base):
    """Tabla maestro de tipos de preguntas disponibles"""
    __tablename__ = 'TiposPreguntas'
    ID = Column('ID', Integer, primary_key=True)
    nombre = Column('nombre', String(50), nullable=False, unique=True)
    descripcion = Column('descripcion', String(200), nullable=True)


# Crear tablas si no existen (no sobrescribe tablas existentes)
Base.metadata.create_all(engine)

# Inicializar tipos de preguntas si la tabla está vacía
@contextmanager
def get_db_session():
    db_session = SessionLocal()
    try:
        yield db_session
    finally:
        db_session.close()


TIPOS_PREGUNTAS_INICIALES = [
    {'nombre': 'short-text', 'descripcion': 'Texto corto (una línea)'},
    {'nombre': 'long-text', 'descripcion': 'Texto largo (múltiples líneas)'},
    {'nombre': 'multiple-choice', 'descripcion': 'Opción múltiple (una sola respuesta)'},
    {'nombre': 'checkbox', 'descripcion': 'Casillas de verificación (múltiples respuestas)'},
    {'nombre': 'dropdown', 'descripcion': 'Lista desplegable'},
    {'nombre': 'rating', 'descripcion': 'Calificación (estrellas)'},
    {'nombre': 'date', 'descripcion': 'Fecha'}
]

with get_db_session() as db_session:
    try:
        any_user = db_session.query(Usuario).first()
    except Exception:
        any_user = None
    if not any_user:
        admin_pw = pbkdf2_sha256.hash('admin123')
        admin_user = Usuario(nombre='admin', correo='admin@example.com', password_hash=admin_pw, admin=1)
        db_session.add(admin_user)
        db_session.commit()
        print("Created default admin 'admin' (password: admin123) in Usuario table for development")
    
    # Inicializar tipos de preguntas
    try:
        tipos_existentes = db_session.query(TipoPregunta).count()
        if tipos_existentes == 0:
            for tipo_data in TIPOS_PREGUNTAS_INICIALES:
                tipo = TipoPregunta(nombre=tipo_data['nombre'], descripcion=tipo_data['descripcion'])
                db_session.add(tipo)
            db_session.commit()
            print("Created 7 question types in TiposPreguntas table")
    except Exception as e:
        print(f"Error initializing question types: {e}")



@app.route('/')
def index():
    return render_template('index.html')


@app.route('/formularios')
def forms():
    # listar formularios; si el usuario es admin verá todos, si no, solo los visibles
    is_admin = bool(session.get('is_admin', False))
    with get_db_session() as db_session:
        # hacer una única consulta con LEFT OUTER JOIN para traer el nombre del autor
        base_q = db_session.query(Formulario, Usuario.nombre).outerjoin(Usuario, Formulario.user_id == Usuario.ID)
        if not is_admin:
            base_q = base_q.filter(Formulario.visible == 1)
        base_q = base_q.order_by(Formulario.fecha_creado.desc())

        rows = base_q.all()

        # ayudar a parsear y formatear fechas a formato legible en español
        def _format_date_string(s: str) -> str:
            if not s:
                return '—'
            # intentar varios parseos prácticos
            dt = None
            try:
                dt = datetime.fromisoformat(s)
            except Exception:
                # formatos comunes
                for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%d/%m/%Y %H:%M:%S', '%d/%m/%Y'):
                    try:
                        dt = datetime.strptime(s, fmt)
                        break
                    except Exception:
                        continue
            if not dt:
                # si no podemos parsear, devolver original (fallback)
                return s
            months = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic']
            mon = months[dt.month-1]
            return f"{dt.day} {mon} {dt.year}, {dt.strftime('%H:%M')}"

        # construir lista de dicts que la plantilla puede consumir (incluye user_name y fechas formateadas)
        forms_list = []
        for form, user_name in rows:
            raw_creado = getattr(form, 'fecha_creado', None)
            raw_mod = getattr(form, 'fecha_mod', None)
            forms_list.append({
                'ID': getattr(form, 'ID', None),
                'user_id': getattr(form, 'user_id', None),
                'nombre': getattr(form, 'nombre', ''),
                'fecha_creado': _format_date_string(raw_creado),
                'fecha_mod': _format_date_string(raw_mod),
                'ruta_form': getattr(form, 'ruta_form', ''),
                'visible': getattr(form, 'visible', 1),
                'user_name': user_name or '—'
            })

    return render_template('forms.html', forms=forms_list, is_admin=is_admin, current_page='forms')


@app.route('/respuestas')
def respuestas():
    """Lista de respuestas del usuario autenticado o de todos si es administrador.
    Los administradores pueden ver todas las respuestas de todos los usuarios.
    Los usuarios normales solo ven sus propias respuestas.
    """
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('index'))
    is_admin = bool(session.get('is_admin', False))

    with get_db_session() as db_session:
        # Si es administrador, trae todas las respuestas; si no, solo las suyas
        base_q = db_session.query(Respuesta, Formulario.nombre, Usuario.nombre).outerjoin(Formulario, Respuesta.form_id == Formulario.ID).outerjoin(Usuario, Respuesta.user_id == Usuario.ID)
        
        if not is_admin:
            # Usuario normal: solo sus respuestas
            base_q = base_q.filter(Respuesta.user_id == user_id)
        # Si es admin, no filtra por usuario (ve todas)
        
        rows = base_q.order_by(Respuesta.fecha_envio.desc()).all()

        def _format_date_string(s: str) -> str:
            if not s:
                return '—'
            try:
                dt = datetime.fromisoformat(s)
            except Exception:
                try:
                    dt = datetime.strptime(s, '%Y-%m-%d')
                except Exception:
                    return s
            months = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic']
            mon = months[dt.month-1]
            return f"{dt.day} {mon} {dt.year}"

        respuestas_list = []
        for resp, form_name, user_name in rows:
            respuestas_list.append({
                'ID': getattr(resp, 'ID', None),
                'form_name': form_name or '—',
                'ruta_respuesta': getattr(resp, 'ruta_respuesta', ''),
                'fecha_envio': _format_date_string(getattr(resp, 'fecha_envio', None)),
                'user_name': user_name or '—',
                'user_id': getattr(resp, 'user_id', None)
            })

    return render_template('respuestas.html', respuestas=respuestas_list, is_admin=is_admin)


@app.route('/formularios/<int:form_id>/respuestas')
def respuestas_por_formulario(form_id: int):
    """Listar respuestas para un formulario concreto. Solo administradores pueden usar esta vista."""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('index'))
    is_admin = bool(session.get('is_admin', False))
    if not is_admin:
        abort(403)

    with get_db_session() as db_session:
        # traer respuestas del formulario, y nombre del formulario
        base_q = db_session.query(Respuesta, Usuario.ID, Usuario.nombre, Formulario.nombre).join(Formulario, Respuesta.form_id == Formulario.ID).outerjoin(Usuario, Respuesta.user_id == Usuario.ID).filter(Respuesta.form_id == form_id)
        rows = base_q.order_by(Respuesta.fecha_envio.desc()).all()

        def _format_date_string(s: str) -> str:
            if not s:
                return '—'
            try:
                dt = datetime.fromisoformat(s)
            except Exception:
                try:
                    dt = datetime.strptime(s, '%Y-%m-%d')
                except Exception:
                    return s
            months = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic']
            mon = months[dt.month-1]
            return f"{dt.day} {mon} {dt.year}"

        respuestas_list = []
        form_name = None
        for resp, uid, uname, fname in rows:
            form_name = fname or form_name
            respuestas_list.append({
                'ID': getattr(resp, 'ID', None),
                'form_name': fname or '—',
                'ruta_respuesta': getattr(resp, 'ruta_respuesta', ''),
                'fecha_envio': _format_date_string(getattr(resp, 'fecha_envio', None)),
                'user_id': getattr(resp, 'user_id', None)
            })

    return render_template('respuestas.html', respuestas=respuestas_list, is_admin=is_admin, form_filter_name=form_name, form_filter_id=form_id)


def _check_password(stored_pw, candidate):
    """Soporta cadenas en claro o hashes generados por werkzeug.
    Si el valor almacenado parece un hash (contiene ':' o '$'), usa check_password_hash,
    si no, compara texto plano (compatibilidad con DB antigua).
    """
    if not stored_pw:
        return False
    # Primero intentar verificar con passlib (nuestras nuevas hashes)
    try:
        if pbkdf2_sha256.verify(candidate, stored_pw):
            return True
    except Exception:
        # si el formato no es reconocido por passlib, seguimos con fallback
        pass

    # Fallback: compatibilidad con hashes generados por werkzeug u otros
    try:
        if stored_pw.startswith('pbkdf2:') or stored_pw.startswith('$'):
            return check_password_hash(stored_pw, candidate)
    except Exception:
        pass

    # Finalmente comparar texto plano por compatibilidad (no recomendado)
    return stored_pw == candidate


@app.route('/formularios/<int:form_id>/delete', methods=['POST'])
def delete_form(form_id: int):
    """Elimina el formulario con id `form_id`.
    Sólo puede borrar el autor del formulario o un admin.
    """
    user_id = session.get('user_id')
    is_admin = bool(session.get('is_admin', False))

    if not user_id:
        # no autenticado
        return redirect(url_for('index'))

    with get_db_session() as db_session:
        form = db_session.query(Formulario).filter(Formulario.ID == form_id).first()
        if not form:
            return redirect(url_for('forms'))
        
        if not is_admin:
            abort(403)

        # eliminar registro
        db_session.delete(form)
        db_session.commit()

    return redirect(url_for('forms'))


@app.route('/formularios/<int:form_id>/toggle_visibility', methods=['POST'])
def toggle_visibility(form_id: int):
    """Alterna la visibilidad del formulario (visible 1 / no visible 0).
    Sólo admin o autor pueden cambiarla.
    """
    user_id = session.get('user_id')
    is_admin = bool(session.get('is_admin', False))

    if not user_id:
        return redirect(url_for('index'))

    with get_db_session() as db_session:
        form = db_session.query(Formulario).filter(Formulario.ID == form_id).first()
        if not form:
            return redirect(url_for('forms'))

        if not is_admin:
            abort(403)

        # toggle
        try:
            form.visible = 0 if (form.visible and int(form.visible) == 1) else 1
        except Exception:
            form.visible = 1

        db_session.add(form)
        db_session.commit()

    return redirect(url_for('forms'))


@app.route('/formularios/create', methods=['POST'])
def create_form():
    """Crea un nuevo Formulario y su archivo JSON.
    Requiere sesión válida y permisos de admin.
    """
    user_id = session.get('user_id')
    is_admin = bool(session.get('is_admin', False))
    if not user_id:
        return redirect(url_for('index'))
    if not is_admin:
        abort(403)
    
    nombre = (request.form.get('nombre') or '').strip()
    if not nombre:
        return redirect(url_for('forms'))

    now = datetime.utcnow().isoformat()
    
    # Generar nombre de archivo (slug)
    nombre_archivo = nombre.lower().replace(' ', '_').replace('/', '_')
    ruta_json = os.path.join(FORMS_DIR, f'{nombre_archivo}.json').replace('\\', '/')
    
    # Asegurar que la carpeta existe
    os.makedirs(os.path.dirname(ruta_json.replace('/', '\\')), exist_ok=True)
    
    with get_db_session() as db_session:
        # Crear registro en BD
        nuevo = Formulario(
            user_id=user_id, 
            nombre=nombre, 
            ruta_form=ruta_json,  # Ruta al JSON
            visible=1, 
            fecha_creado=now, 
            fecha_mod=now
        )
        db_session.add(nuevo)
        db_session.flush()  # Para obtener el ID
        form_id = nuevo.ID
        db_session.commit()
    
    # Crear archivo JSON inicial
    datos_formulario = {
        "id": form_id,
        "nombre": nombre,
        "descripcion": "",
        "preguntas": [],
        "creado": now,
        "modificado": now
    }
    
    try:
        with open(ruta_json, 'w', encoding='utf-8') as f:
            json.dump(datos_formulario, f, indent=2, ensure_ascii=False)
    except Exception as e:
        app.logger.error(f"Error creating JSON file: {e}")

    return redirect(url_for('forms'))


def is_valid_email(value: str) -> bool:
    """Comprueba de forma sencilla si una cadena tiene formato de email.
    Usamos una comprobación práctica (no completa RFC) suficiente para validación de formulario.
    """
    if not value or '@' not in value:
        return False
    # patrón simple: algo@dominio.ext (no admite espacios)
    pattern = r"[^@\s]+@[^@\s]+\.[^@\s]+"
    return re.fullmatch(pattern, value) is not None


@app.route('/login', methods=['POST'])
def login():
    user_input = request.form.get('user', '').strip()
    pwd = request.form.get('password', '')
    if not user_input or not pwd:
        return render_template('index.html', error='Usuario o contraseña inválidos')

    # Si el usuario introducido parece un correo, validar su formato
    if '@' in user_input and not is_valid_email(user_input):
        return render_template('index.html', error='El correo proporcionado no tiene formato válido')

    with get_db_session() as db_session:
        # Buscar usuario de forma case-insensitive tanto por nombre como por correo
        try:
            user = db_session.query(Usuario).filter(
                or_(Usuario.nombre.ilike(user_input), Usuario.correo.ilike(user_input))
            ).first()
        except Exception:
            # Fallback a comparación exacta si ilike no es soportado por el dialecto
            user = db_session.query(Usuario).filter(
                or_(Usuario.nombre == user_input, Usuario.correo == user_input)
            ).first()

        if not user:
            app.logger.debug("Login failed: user not found for input=%s", user_input)
            return render_template('index.html', error='Usuario no encontrado')

        # comprobar contraseña
        if _check_password(user.password_hash, pwd):
            app.logger.debug("Login success: user id=%s", getattr(user, 'ID', 'unknown'))
            # establecer sesión (flask.session)
            session['user_id'] = user.ID
            session['username'] = user.nombre
            session['is_admin'] = bool(user.admin)
            return redirect(url_for('forms'))

        app.logger.debug("Login failed: wrong password for user id=%s", getattr(user, 'ID', 'unknown'))
        return render_template('index.html', error='Contraseña incorrecta')


@app.route('/login/google')
def google_login():
    redirect_uri = url_for('google_authorize', _external=True)
    return oauth.google.authorize_redirect(redirect_uri)


@app.route('/authorize')
def google_authorize():
    try:
        token = oauth.google.authorize_access_token()
        user_info = token.get('userinfo')
        if not user_info:
            # Fallback if userinfo is not in token structure
            user_info = oauth.google.get('https://www.googleapis.com/oauth2/v3/userinfo').json()
            
        email = user_info['email']
        name = user_info.get('name', email.split('@')[0])
        
        with get_db_session() as db_session:
            user = db_session.query(Usuario).filter(Usuario.correo == email).first()
            if not user:
                # Generar una contraseña aleatoria muy segura para cumplir con el modelo
                import secrets
                random_pwd = secrets.token_urlsafe(32)
                pw_hash = pbkdf2_sha256.hash(random_pwd)
                
                user = Usuario(
                    nombre=name,
                    correo=email,
                    password_hash=pw_hash,
                    admin=0
                )
                db_session.add(user)
                db_session.commit()
                db_session.refresh(user)
            
            session['user_id'] = user.ID
            session['username'] = user.nombre
            session['is_admin'] = bool(user.admin)
            
        return redirect(url_for('forms'))
    except Exception as e:
        app.logger.error(f"Error in Google OAuth: {e}")
        return render_template('index.html', error='Error al autenticar con Google')



@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('register.html')

    nombre = request.form.get('nombre', '').strip()
    apellidos = request.form.get('apellidos', '').strip()
    correo = request.form.get('correo', '').strip()
    password = request.form.get('password', '')
    c_postal = request.form.get('c_postal', None)

    if not nombre or not apellidos or not correo or not password or not c_postal:
        return render_template('register.html', error='Todos los campos son obligatorios')

    # Validación del formato del correo
    if not is_valid_email(correo):
        return render_template('register.html', error='El correo proporcionado no tiene formato válido')

    with get_db_session() as db_session:
        existing = db_session.query(Usuario).filter(
            or_(Usuario.nombre == nombre, Usuario.correo == correo)
        ).first()
        if existing:
            return render_template('register.html', error='Nombre o correo ya existentes')

        # hashear contraseña usando passlib
        pw_hash = pbkdf2_sha256.hash(password)
        try:
            c_postal_int = int(c_postal)
        except (ValueError, TypeError):
            return render_template('register.html', error='El código postal debe contener solo dígitos')

        new_user = Usuario(
            nombre=nombre,
            apellidos=apellidos,
            correo=correo,
            password_hash=pw_hash,
            c_postal=c_postal_int
        )
        db_session.add(new_user)
        db_session.commit()
        # iniciar sesión tras registro (flask.session)
        session['user_id'] = new_user.ID
        session['username'] = new_user.nombre
        session['is_admin'] = bool(new_user.admin)

    return redirect(url_for('forms'))


@app.route('/logout')
def logout():
    """Cierra la sesión del usuario y redirige a la página de inicio."""
    session.clear()
    return redirect(url_for('index'))


@app.route('/perfil')
def perfil():
    """Renderiza la página de perfil del usuario (mínimo por ahora).
    Redirige al índice si no hay usuario autenticado."""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('index'))
    username = session.get('username')
    is_admin = bool(session.get('is_admin', False))
    # obtener datos del usuario desde la base para mostrarlos en el perfil
    user_data = None
    with get_db_session() as db_session:
        try:
            u = db_session.query(Usuario).filter(Usuario.ID == user_id).first()
        except Exception:
            u = None
        if u:
            user_data = {
                'ID': getattr(u, 'ID', None),
                'nombre': getattr(u, 'nombre', ''),
                'apellidos': getattr(u, 'apellidos', ''),
                'correo': getattr(u, 'correo', ''),
                'c_postal': getattr(u, 'c_postal', ''),
                'admin': bool(getattr(u, 'admin', False))
            }

    profile_msg = session.pop('profile_msg', None)
    return render_template('perfil.html', username=username, is_admin=is_admin, user=user_data, profile_msg=profile_msg)


@app.route('/perfil/editar', methods=['GET', 'POST'])
def edit_perfil():
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('index'))

    with get_db_session() as db_session:
        u = db_session.query(Usuario).filter(Usuario.ID == user_id).first()
        if not u:
            return redirect(url_for('index'))

        if request.method == 'GET':
            user_data = {
                'ID': getattr(u, 'ID', None),
                'nombre': getattr(u, 'nombre', ''),
                'apellidos': getattr(u, 'apellidos', ''),
                'correo': getattr(u, 'correo', ''),
                'c_postal': getattr(u, 'c_postal', ''),
                'admin': bool(getattr(u, 'admin', False))
            }
            return render_template('perfil_edit.html', user=user_data)

        # POST: procesar actualización
        nombre = (request.form.get('nombre') or '').strip()
        apellidos = (request.form.get('apellidos') or '').strip()
        correo = (request.form.get('correo') or '').strip()
        c_postal = request.form.get('c_postal', '').strip()
        new_password = request.form.get('password', '')

        if not nombre or not correo or not c_postal or not apellidos:
            return render_template('perfil_edit.html', user={ 'nombre': nombre, 'apellidos': apellidos, 'correo': correo, 'c_postal': c_postal }, error='Nombre, apellidos, correo y código postal son obligatorios')

        if not is_valid_email(correo):
            return render_template('perfil_edit.html', user={ 'nombre': nombre, 'apellidos': apellidos, 'correo': correo, 'c_postal': c_postal }, error='El correo no tiene formato válido')

        try:
            c_postal_int = int(c_postal)
        except Exception:
            return render_template('perfil_edit.html', user={ 'nombre': nombre, 'apellidos': apellidos, 'correo': correo, 'c_postal': c_postal }, error='El código postal debe ser numérico')

        # aplicar cambios
        u.nombre = nombre
        u.apellidos = apellidos
        u.correo = correo
        u.c_postal = c_postal_int
        if new_password:
            try:
                u.password_hash = pbkdf2_sha256.hash(new_password)
            except Exception:
                pass

        db_session.add(u)
        db_session.commit()

    # actualizar nombre en sesión
    session['username'] = nombre
    session['profile_msg'] = 'Perfil actualizado correctamente'
    return redirect(url_for('perfil'))


# ===== API Routes para Form Builder =====

@app.route("/api/tipos-preguntas", methods=['GET'])
def get_tipos_preguntas():
    """Obtener los tipos de preguntas disponibles"""
    with get_db_session() as db_session:
        tipos = db_session.query(TipoPregunta).all()
        tipos_list = [
            {'id': t.ID, 'nombre': t.nombre, 'descripcion': t.descripcion}
            for t in tipos
        ]
        return jsonify(tipos_list)


@app.route("/api/formularios/<int:form_id>", methods=['GET'])
def get_formulario(form_id):
    """Obtener formulario con sus preguntas desde JSON"""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'No autorizado'}), 401
    
    with get_db_session() as db_session:
        formulario = db_session.query(Formulario).filter(Formulario.ID == form_id).first()
        if not formulario:
            return jsonify({'error': 'Formulario no encontrado'}), 404
        
        # Verificar permisos (admin, autor, o responder formulario)
        is_admin = bool(session.get('is_admin', False))
        current_path = request.path
        is_responding = '/responder-formulario' in request.referrer if request.referrer else False
        
        # Si no es admin ni autor, solo puede acceder si está respondiendo el formulario
        if formulario.user_id != user_id and not is_admin:
            # Permitir si está intentando responder el formulario
            if not is_responding:
                return jsonify({'error': 'No tienes permiso'}), 403
    
    # Cargar desde JSON
    try:
        ruta_json = formulario.ruta_form
        if os.path.exists(ruta_json):
            with open(ruta_json, 'r', encoding='utf-8') as f:
                datos = json.load(f)
            
            # Convertir formato JSON al formato que espera el React
            preguntas = []
            for preg_data in datos.get('preguntas', []):
                preg_dict = {
                    'id': preg_data.get('id'),
                    'type': preg_data.get('tipo', 'short-text'),
                    'text': preg_data.get('texto', ''),
                    'required': preg_data.get('requerida', False),
                    'options': preg_data.get('opciones', []),
                    'image': preg_data.get('imagen', None)
                }
                preguntas.append(preg_dict)
            
            return jsonify({
                'title': datos.get('nombre', formulario.nombre),
                'description': datos.get('descripcion', ''),
                'theme': datos.get('theme', 'default'),
                'questions': preguntas
            })

        else:
            # Si el JSON no existe, retornar estructura vacía
            return jsonify({
                'title': formulario.nombre,
                'description': '',
                'questions': []
            })
    except Exception as e:
        app.logger.error(f"Error loading JSON: {e}")
        return jsonify({'error': 'Error cargando formulario'}), 500


@app.route("/api/formularios", methods=['POST'])
def create_formulario_api():
    """Crear nuevo formulario y guardarlo en JSON"""
    user_id = session.get('user_id')
    is_admin = bool(session.get('is_admin', False))
    
    if not user_id or not is_admin:
        return jsonify({'error': 'No autorizado'}), 401
    
    data = request.get_json()
    titulo = data.get('title', 'Sin título')
    descripcion = data.get('description', '')
    preguntas = data.get('questions', [])
    
    now = datetime.utcnow().isoformat()
    
    # Generar nombre de archivo (slug)
    nombre_archivo = titulo.lower().replace(' ', '_').replace('/', '_')
    ruta_json = os.path.join(FORMS_DIR, f'{nombre_archivo}.json').replace('\\', '/')
    
    # Asegurar que la carpeta existe
    os.makedirs(os.path.dirname(ruta_json.replace('/', '\\')), exist_ok=True)
    
    with get_db_session() as db_session:
        nuevo_form = Formulario(
            user_id=user_id,
            nombre=titulo,
            ruta_form=ruta_json,
            visible=1,
            fecha_creado=now,
            fecha_mod=now
        )
        db_session.add(nuevo_form)
        db_session.flush()
        form_id = nuevo_form.ID
        db_session.commit()
    
    # Guardar en JSON
    try:
        datos_formulario = {
            "id": form_id,
            "nombre": titulo,
            "descripcion": descripcion,
            "theme": data.get('theme', 'default'),
            "preguntas": preguntas,
            "creado": now,
            "modificado": now
        }

        
        with open(ruta_json, 'w', encoding='utf-8') as f:
            json.dump(datos_formulario, f, indent=2, ensure_ascii=False)
        
        return jsonify({'form_id': form_id}), 201
    except Exception as e:
        app.logger.error(f"Error saving JSON: {e}")
        return jsonify({'error': 'Error guardando formulario'}), 500


@app.route("/api/formularios/<int:form_id>", methods=['PUT'])
def update_formulario_api(form_id):
    """Actualizar formulario: guardar preguntas en JSON"""
    user_id = session.get('user_id')
    is_admin = bool(session.get('is_admin', False))
    
    if not user_id or not is_admin:
        return jsonify({'error': 'No autorizado'}), 401
    
    data = request.get_json()
    titulo = data.get('title', 'Sin título')
    descripcion = data.get('description', '')
    preguntas = data.get('questions', [])
    
    with get_db_session() as db_session:
        formulario = db_session.query(Formulario).filter(Formulario.ID == form_id).first()
        if not formulario:
            return jsonify({'error': 'Formulario no encontrado'}), 404
        
        # Verificar permisos
        if formulario.user_id != user_id and not is_admin:
            return jsonify({'error': 'No tienes permiso'}), 403
        
        # Actualizar fecha de modificación
        formulario.nombre = titulo
        formulario.fecha_mod = datetime.utcnow().isoformat()
        db_session.commit()
    
    # Guardar en JSON (todas las preguntas con sus datos)
    try:
        ruta_json = formulario.ruta_form
        
        # Convertir formato React al formato JSON
        preguntas_json = []
        for idx, preg in enumerate(preguntas):
            preg_json = {
                'id': preg.get('id'),
                'tipo': preg.get('type', 'short-text'),
                'tipo_id': None,  # Se puede usar para referencias futuras
                'texto': preg.get('text', ''),
                'requerida': preg.get('required', False),
                'opciones': preg.get('options', []),
                'imagen': preg.get('image', None),
                'orden': idx
            }
            preguntas_json.append(preg_json)
        
        datos_formulario = {
            "id": form_id,
            "nombre": titulo,
            "descripcion": descripcion,
            "theme": data.get('theme', 'default'),
            "preguntas": preguntas_json,
            "creado": formulario.fecha_creado,
            "modificado": formulario.fecha_mod
        }

        
        # Asegurar que la carpeta existe
        os.makedirs(os.path.dirname(ruta_json), exist_ok=True)
        # al abrilo en windows las rutas dan fallos por las barras y la creacion de carpetas
       # os.makedirs(os.path.dirname(ruta_json.replace('/', '\\\\')), exist_ok=True)
       
        
        with open(ruta_json, 'w', encoding='utf-8') as f:
            json.dump(datos_formulario, f, indent=2, ensure_ascii=False)
        
        return jsonify({'form_id': form_id}), 200
    except Exception as e:
        app.logger.error(f"Error saving JSON: {e}")
        return jsonify({'error': 'Error guardando formulario'}), 500


@app.route("/api/respuestas/<int:form_id>", methods=['POST'])
def guardar_respuestas(form_id):
    """Guardar respuestas de un formulario en JSON y BD"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({'error': 'No autorizado'}), 401
    
    data = request.get_json()
    respuestas = data.get('respuestas', {})
    
    with get_db_session() as db_session:
        formulario = db_session.query(Formulario).filter(Formulario.ID == form_id).first()
        if not formulario:
            return jsonify({'error': 'Formulario no encontrado'}), 404
        
        # Crear nombre para el archivo de respuesta
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_archivo = f"formulario_{form_id}_{user_id}_{timestamp}.json"
        
        # Ruta donde guardar las respuestas
        respuestas_dir = os.path.join(BASE_DIR, "respuestas")
        os.makedirs(respuestas_dir, exist_ok=True)
        
        ruta_respuesta = os.path.join(respuestas_dir, nombre_archivo).replace('\\', '/')
        #ruta_respuesta = os.path.join(respuestas_dir, nombre_archivo)
      
        
        
        # Estructura de datos de la respuesta
        datos_respuesta = {
            "id_formulario": form_id,
            "id_usuario": user_id,
            "nombre_formulario": formulario.nombre,
            "respuestas": respuestas,
            "fecha_respuesta": datetime.now().isoformat(),
            "ip_usuario": request.remote_addr
        }
        
        try:
            # Guardar JSON
            with open(ruta_respuesta, 'w', encoding='utf-8') as f:
                json.dump(datos_respuesta, f, indent=2, ensure_ascii=False)
            
            # Guardar en BD
            nueva_respuesta = Respuesta(
                user_id=user_id,
                form_id=form_id,
                fecha_envio=datetime.now().isoformat(),
                ruta_respuesta=ruta_respuesta
            )
            db_session.add(nueva_respuesta)
            db_session.commit()
            
            return jsonify({'success': True, 'mensaje': 'Respuestas guardadas correctamente'}), 200
        except Exception as e:
            db_session.rollback()
            app.logger.error(f"Error saving responses: {e}")
            return jsonify({'error': 'Error guardando respuestas'}), 500


@app.route("/api/respuestas/archivo/<path:filepath>", methods=['GET'])
def obtener_respuesta_json(filepath):
    """Obtener contenido de un archivo JSON de respuesta con el formulario completo"""
    user_id = session.get('user_id')
    is_admin = bool(session.get('is_admin', False))
    
    if not user_id:
        return jsonify({'error': 'No autorizado'}), 401
    
    # Validar que el archivo existe y pertenece al usuario actual
    respuestas_dir = os.path.join(BASE_DIR, "respuestas")
    ruta_completa = os.path.join(respuestas_dir, filepath).replace('\\', '/')
    
    # Verificar que la ruta está dentro del directorio permitido
    if not os.path.abspath(ruta_completa).startswith(os.path.abspath(respuestas_dir)):
        return jsonify({'error': 'Acceso denegado'}), 403
    
    try:
        with open(ruta_completa, 'r', encoding='utf-8') as f:
            respuesta_data = json.load(f)
        
        # Verificar que el usuario es propietario de esta respuesta o es administrador
        if respuesta_data.get('id_usuario') != user_id and not is_admin:
            return jsonify({'error': 'No autorizado para ver esta respuesta'}), 403
        
        # Obtener el formulario original para mostrar junto con las respuestas
        form_id = respuesta_data.get('id_formulario')
        with get_db_session() as db_session:
            formulario = db_session.query(Formulario).filter(Formulario.ID == form_id).first()
            if formulario and os.path.exists(formulario.ruta_form):
                with open(formulario.ruta_form, 'r', encoding='utf-8') as f:
                    form_data = json.load(f)
                
                # Convertir preguntas al formato que espera React
                preguntas = []
                for preg_data in form_data.get('preguntas', []):
                    preg_dict = {
                        'id': preg_data.get('id'),
                        'type': preg_data.get('tipo', 'short-text'),
                        'text': preg_data.get('texto', ''),
                        'required': preg_data.get('requerida', False),
                        'options': preg_data.get('opciones', []),
                        'image': preg_data.get('imagen')
                    }
                    preguntas.append(preg_dict)
                
                # Devolver formulario con respuestas
                return jsonify({
                    'title': form_data.get('nombre', 'Formulario'),
                    'description': form_data.get('descripcion', ''),
                    'questions': preguntas,
                    'respuestas': respuesta_data.get('respuestas', {}),
                    'fecha_respuesta': respuesta_data.get('fecha_respuesta'),
                    'readonly': True
                }), 200
        
        # Si no se puede cargar el formulario, devolver solo las respuestas
        return jsonify(respuesta_data), 200
    except FileNotFoundError:
        return jsonify({'error': 'Archivo no encontrado'}), 404
    except Exception as e:
        app.logger.error(f"Error reading response file: {e}")
        return jsonify({'error': 'Error al leer el archivo'}), 500


@app.route("/form-builder")
def form_builder():
    """Renderizar el form builder (verificar sesión primero)"""
    user_id = session.get('user_id')
    is_admin = bool(session.get('is_admin', False))
    
    if not user_id or not is_admin:
        return redirect(url_for('index'))
    
    return send_from_directory("form_builder/build", "index.html")

@app.route("/form-builder/static/<path:filename>")
def form_builder_static(filename):
    return send_from_directory("form_builder/build/static", filename)

@app.route("/form-builder/<path:filename>")
def form_builder_files(filename):
    return send_from_directory("form_builder/build", filename)

@app.route("/responder-formulario")
def responder_formulario():
    """Renderizar la página para responder un formulario"""
    user_id = session.get('user_id')
    
    if not user_id:
        return redirect(url_for('login'))
    
    form_id = request.args.get('form_id')
    if not form_id:
        return redirect(url_for('formularios'))
    
    return send_from_directory("form_builder/build", "index.html")

@app.route("/responder-formulario/static/<path:filename>")
def responder_static(filename):
    return send_from_directory("form_builder/build/static", filename)

@app.route("/responder-formulario/<path:filename>")
def responder_files(filename):
    return send_from_directory("form_builder/build", filename)

@app.route('/exportar-csv/<int:form_id>')
def exportar_csv(form_id):
    """Exportar todas las respuestas de un formulario a CSV"""
    user_id = session.get('user_id')
    is_admin = bool(session.get('is_admin', False))
    
    if not user_id or not is_admin:
        abort(403)

    # 1. Obtener el formulario de la BD para sacar su ruta_form
    with get_db_session() as db_session:
        formulario = db_session.query(Formulario).filter(Formulario.ID == form_id).first()
        if not formulario:
            return "Formulario no encontrado", 404

    # 2. Leer el JSON original del formulario para mapear los ID con los Textos de las preguntas
    mapa_preguntas = {}
    if os.path.exists(formulario.ruta_form):
        with open(formulario.ruta_form, 'r', encoding='utf-8') as f:
            form_data = json.load(f)
            for preg in form_data.get('preguntas', []):
                # Guardamos id_pregunta -> texto_pregunta
                mapa_preguntas[str(preg.get('id'))] = preg.get('texto', f"Pregunta {preg.get('id')}")

    # 3. Buscar las respuestas de este formulario
    respuestas_dir = os.path.join(BASE_DIR, "respuestas")
    if not os.path.exists(respuestas_dir):
        return "No hay carpeta de respuestas", 404

    archivos_respuesta = [f for f in os.listdir(respuestas_dir) if f.startswith(f"formulario_{form_id}_") and f.endswith(".json")]
    
    if not archivos_respuesta:
        return "No hay respuestas para este formulario", 404

    # 4. Procesar todos los archivos JSON y construir las filas del CSV
    datos_csv = []
    columnas_dinamicas = set()

    for archivo in archivos_respuesta:
        ruta = os.path.join(respuestas_dir, archivo)
        try:
            with open(ruta, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
                # Columnas fijas base
                fila = {
                    "ID Usuario": data.get("id_usuario", "Desconocido"),
                    "Fecha y Hora": data.get("fecha_respuesta", ""),
                    "IP": data.get("ip_usuario", "")
                }
                
                # Columnas dinámicas (las respuestas a cada pregunta)
                respuestas_usuario = data.get("respuestas", {})
                for q_id, respuesta in respuestas_usuario.items():
                    # Usar el texto de la pregunta real (o un texto genérico si la pregunta fue borrada)
                    titulo_columna = mapa_preguntas.get(str(q_id), f"Preg. Borrada ({q_id})")
                    columnas_dinamicas.add(titulo_columna)
                    
                    if isinstance(respuesta, list):
                        fila[titulo_columna] = " | ".join(str(r) for r in respuesta)
                    else:
                        fila[titulo_columna] = str(respuesta)
                
                datos_csv.append(fila)
        except Exception as e:
            app.logger.error(f"Error leyendo respuesta {archivo}: {e}")

    # 5. Generar archivo CSV en memoria
    output = io.StringIO()
    output.write('\ufeff') # BOM para que Excel lea los acentos y las 'ñ' correctamente
    
    # Ordenar columnas: Primero las fijas, luego las dinámicas ordenadas alfabéticamente
    todas_columnas = ["ID Usuario", "Fecha y Hora", "IP"] + sorted(list(columnas_dinamicas))
    
    escritor = csv.DictWriter(output, fieldnames=todas_columnas)
    escritor.writeheader()
    escritor.writerows(datos_csv)

    # 6. Devolver el archivo descargable
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment;filename={formulario.nombre.replace(' ', '_')}_Respuestas.csv"}
    )


@app.route('/contacto', methods=['GET', 'POST'])
def contacto():
    enviado = False
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        email = request.form.get('email')
        mensaje = request.form.get('mensaje')
        
        print(f"📬 NUEVO MENSAJE DE CONTACTO:")
        print(f"Nombre: {nombre} | Email: {email}")
        print(f"Mensaje: {mensaje}")
        print("-" * 30)
        
        enviado = True
    return render_template('contacto.html', enviado=enviado)


@app.route('/api/exportar-gmail/<int:form_id>', methods=['POST'])
def exportar_gmail(form_id):
    """Enviar respuestas del formulario por Gmail"""
    user_id = session.get('user_id')
    is_admin = bool(session.get('is_admin', False))
    
    if not user_id or not is_admin:
        return jsonify({'error': 'No autorizado'}), 403

    recipient_email = request.json.get('email')
    if not recipient_email or not is_valid_email(recipient_email):
        return jsonify({'error': 'Email de destino no válido'}), 400

    # 1. Obtener datos (mismo proceso que CSV)
    with get_db_session() as db_session:
        formulario = db_session.query(Formulario).filter(Formulario.ID == form_id).first()
        if not formulario:
            return jsonify({'error': 'Formulario no encontrado'}), 404

    # 2. Buscar respuestas
    respuestas_dir = os.path.join(BASE_DIR, "respuestas")
    archivos = [f for f in os.listdir(respuestas_dir) if f.startswith(f"formulario_{form_id}_") and f.endswith(".json")]
    
    if not archivos:
        return jsonify({'error': 'No hay respuestas para enviar'}), 404

    # 3. Construir cuerpo del mensaje (resumen simple)
    cuerpo = f"Resumen de respuestas para el formulario: {formulario.nombre}\n\n"
    cuerpo += f"Total de respuestas: {len(archivos)}\n\n"
    cuerpo += "Para ver el detalle completo, por favor consulte el panel de administración."

    # 4. Enviar Email
    smtp_server = "smtp.gmail.com"
    smtp_port = 587
    sender_email = os.environ.get('GMAIL_USER')
    sender_password = os.environ.get('GMAIL_APP_PASSWORD')

    if not sender_email or not sender_password:
        return jsonify({'error': 'Configuración de Gmail faltante en .env (GMAIL_USER, GMAIL_APP_PASSWORD)'}), 500

    try:
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = recipient_email
        msg['Subject'] = f"Respuestas Formulario: {formulario.nombre}"
        msg.attach(MIMEText(cuerpo, 'plain'))

        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()

        return jsonify({'success': True, 'message': 'Email enviado correctamente'}), 200
    except Exception as e:
        app.logger.error(f"Error enviando email: {e}")
        return jsonify({'error': f'Error al enviar el email: {str(e)}'}), 500


if __name__ == '__main__':

    app.run(debug=True)