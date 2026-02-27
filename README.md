# 📋 Forms Creator

Un sistema completo para crear, gestionar y responder formularios dinámicos. Construido con **Flask** (backend) y **React** (frontend), con almacenamiento en **SQLite** y **JSON**.

## ✨ Características

### 🎨 Form Builder
- **7 tipos de preguntas soportadas:**
  - Texto corto
  - Texto largo
  - Opción múltiple
  - Casillas de verificación
  - Lista desplegable
  - Calificación (estrellas)
  - Fecha

- **Interfaz moderna** con 3 columnas:
  - Panel de tipos de preguntas
  - Vista previa en tiempo real
  - Editor de propiedades

- **Funcionalidades:**
  - Agregar/eliminar preguntas
  - Reordenar preguntas (mover arriba/abajo)
  - Marcar preguntas como requeridas
  - Previsualización antes de guardar
  - Descripción y título para cada formulario

### 📝 Respondedor de Formularios
- Interfaz amigable para usuarios finales
- Validación de campos requeridos
- Se abre en nueva pestaña
- Almacenamiento de respuestas en JSON + Base de datos

### 📊 Visualización de Respuestas
- Los **administradores** pueden ver **todas las respuestas** del sistema
- Los **usuarios** ven solo sus propias respuestas
- Visualización de respuestas como formulario **relleno y read-only**
- Incluye fecha, hora y usuario que respondió

### 🔐 Control de Acceso
- Sistema de autenticación con contraseñas hasheadas
- Roles: Usuario normal vs Administrador
- Permisos específicos por rol
- Edición de formularios solo por administrador

## 🛠️ Tecnologías

### Backend
- **Flask** - Framework web Python
- **SQLAlchemy** - ORM para base de datos
- **SQLite** - Base de datos
- **Passlib** - Hashing de contraseñas
- **Python 3.13**

### Frontend
- **React 19.2.0** - UI framework
- **Vanilla CSS** - Estilos personalizados
- **Diseño moderno** con gradientes y animaciones

### Almacenamiento
- **SQLite** (forms.db) - Datos maestros y respuestas
- **JSON** (formularios/) - Estructura completa de formularios
- **JSON** (respuestas/) - Respuestas de usuarios

## 📁 Estructura del Proyecto

```
Forms_creator/
├── app.py                    # Backend Flask (978 líneas)
├── forms.db                  # Base de datos SQLite
├── requirements.txt          # Dependencias Python
├── package.json              # Dependencias Node
├── .gitignore                # Configuración Git
│
├── form_builder/             # React App
│   ├── src/
│   │   ├── App.js            # Componente principal
│   │   ├── components/
│   │   │   ├── FormBuilder.js      # Editor de formularios
│   │   │   └── FormResponder.js    # Respondedor
│   │   └── styles/           # Estilos CSS
│   ├── public/               # Assets públicos
│   └── build/                # Build compilado
│
├── formularios/              # JSON de formularios
│   └── *.json               # {nombre_formulario}.json
│
├── respuestas/              # JSON de respuestas
│   └── *.json               # formulario_{id}_{user}_{timestamp}.json
│
├── static/
│   ├── css/                 # Estilos personalizados
│   ├── js/                  # Scripts frontend
│   └── images/              # Imágenes y logos
│
├── Templates/               # HTML templates Jinja2
│   ├── base.html
│   ├── forms.html
│   ├── respuestas.html
│   └── ...
│
└── README.md                # Este archivo
```

## 🚀 Instalación

### Requisitos previos
- Python 3.13+
- Node.js 18+
- npm

### Pasos de instalación

1. **Clonar/descargar el proyecto**
```bash
cd Forms_creator
```

2. **Instalar dependencias Python (Backend)**
```bash
pip install -r requirements.txt
```

3. **Instalar dependencias Node (Frontend/React)**
```bash
cd form_builder
npm install
npm run build
cd ..
```

4. **Ejecutar el servidor**
```bash
python app.py
```

El servidor estará disponible en `http://127.0.0.1:5000`

### Nota sobre dependencias
- **Backend (Python):** Especificadas en `requirements.txt`
  - Flask, SQLAlchemy, Passlib, etc.
- **Frontend (Node/React):** Especificadas en `form_builder/package.json`
  - React 19.2.0
  - SurveyJS (survey-core, survey-creator-react)
  - React-Scripts y testing libraries

## 📖 Uso

### Credenciales por defecto
- **Usuario:** admin
- **Contraseña:** admin123

### Flujo principal

1. **Crear formulario** (Admin)
   - Ir a "Formularios"
   - Hacer clic en "+" para nuevo formulario
   - Ingresar nombre
   - Editar en Form Builder

2. **Editar formulario** (Admin)
   - Click en lápiz ✏️
   - Agregar preguntas
   - Ordenar preguntas con botones
   - Ver preview
   - Guardar

3. **Responder formulario** (Todos)
   - Ir a "Formularios"
   - Click en "Responder"
   - Completar formulario
   - Enviar

4. **Ver respuestas** (Admin ve todas, Usuario ve las suyas)
   - Ir a "Respuestas"
   - Ver lista de respuestas
   - Click en respuesta para ver detalles
   - Se muestra formulario relleno (read-only)

## 🔧 Configuración

### Variables de entorno
```bash
# Puerto del servidor (default: 5000)
FLASK_ENV=development

# Directorio de formularios JSON
FORMS_DIR=./formularios

# Secret key para sesiones
FLASK_SECRET_KEY=tu_clave_secreta
```

### Base de datos
- Ubicación: `forms.db`
- Tablas:
  - **Usuario** - Usuarios del sistema
  - **Formularios** - Metadatos de formularios
  - **Respuestas** - Registro de respuestas
  - **TiposPreguntas** - Tipos disponibles

## 📊 Modelo de datos

### Estructura JSON de formulario
```json
{
  "nombre": "Encuesta 2025",
  "descripcion": "Encuesta anual de satisfacción",
  "preguntas": [
    {
      "id": "1234567890",
      "tipo": "short-text",
      "texto": "¿Cuál es tu nombre?",
      "requerida": true,
      "opciones": []
    }
  ]
}
```

### Estructura JSON de respuesta
```json
{
  "id_formulario": 9,
  "id_usuario": 8,
  "nombre_formulario": "Encuesta 2025",
  "fecha_respuesta": "2025-11-18T13:55:57",
  "ip_usuario": "127.0.0.1",
  "respuestas": {
    "1234567890": "Juan Pérez"
  }
}
```

## 🔌 API Endpoints

### Formularios
- `GET /api/formularios/<id>` - Obtener formulario por ID
- `PUT /api/formularios/<id>` - Guardar formulario
- `GET /formularios` - Listar formularios
- `POST /formularios/crear` - Crear nuevo formulario

### Respuestas
- `POST /api/respuestas/<id>` - Enviar respuesta
- `GET /respuestas` - Listar respuestas (filtrado por usuario/admin)
- `GET /api/respuestas/archivo/<filepath>` - Obtener respuesta específica

### Usuarios
- `POST /login` - Iniciar sesión
- `POST /register` - Registrarse
- `GET /logout` - Cerrar sesión

## 🎯 Mejoras futuras

- [ ] Exportar respuestas a CSV/Excel
- [ ] Análisis estadísticos de respuestas
- [ ] Lógica condicional en preguntas
- [ ] Temas personalizables
- [ ] Integración con servicios de email
- [ ] API pública para terceros
- [ ] Autenticación con OAuth
- [ ] Acceso colaborativo a formularios

## 🐛 Conocidas limitaciones

- No hay historial de versiones de formularios
- Las respuestas una vez enviadas no se pueden editar
- Máximo 1 respuesta por usuario por formulario
- No hay búsqueda avanzada en respuestas

## 📝 Licencia

Este proyecto es de uso educativo y privado.

## 👥 Contribuir

Para reportar bugs o sugerir mejoras, contacta al administrador.

## 📞 Soporte

Para problemas técnicos:
1. Revisar logs del servidor (`app.log`)
2. Verificar que Python 3.13+ esté instalado
3. Comprobar que el puerto 5000 esté disponible
4. Reiniciar el servidor

---

**Última actualización:** 18 de noviembre de 2025  
**Versión:** 1.0.0  
**Estado:** Producción
