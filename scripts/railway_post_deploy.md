# Despliegue en Railway (FRECANVAL)

## 1. Crear proyecto
- [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub** → `Tesis_FRECANVAL`.

## 2. PostgreSQL
- **+ New** → **Database** → **PostgreSQL**.
- En el servicio **web**, **Variables** → **Add Reference** → `DATABASE_URL` del plugin Postgres.

## 3. Variables del servicio web
```
DEBUG=False
SECRET_KEY=<genera una clave larga aleatoria>
OPENAI_API_KEY=<opcional, asistente IA>
```
Tras generar dominio público, añade (sustituye tu dominio):
```
RAILWAY_PUBLIC_DOMAIN=tu-proyecto.up.railway.app
CSRF_TRUSTED_ORIGINS=https://tu-proyecto.up.railway.app
```

## 4. Dominio
- Servicio web → **Settings** → **Networking** → **Generate Domain**.

## 5. Datos iniciales (una sola vez)
En Railway → servicio web → **Shell** o CLI:
```bash
python manage.py loaddata fixtures/frecanval_datos.json
python manage.py crear_usuarios_frecanval
```

## 6. PDFs persistentes (recomendado)
- **Volume** montado en `/app/media` (o la ruta de `MEDIA_ROOT`).
- Variable opcional: `MEDIA_ROOT=/app/media`.

## 7. Comprobación
- `migrate` y `collectstatic` corren en el despliegue (`railway.toml` / `Procfile`).
- Abre `https://tu-dominio.up.railway.app/login/`.
