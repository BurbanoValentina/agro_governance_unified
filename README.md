# Auditoría Agro-IA — Plataforma unificada (Django + SQLite + Telegram + Docker)

Versión "más grande" del proyecto de hackathon `agro_ai_governance_pro` (que era
FastAPI + Next.js). Aquí se porta **la misma lógica de negocio** (catálogo de
reglas, perfiles de material, score de riesgo y cadena de auditoría por hash)
a **Django + SQLite**, y se le agrega un **bot de Telegram** como segundo
canal de entrada. Todo corre con **Docker**.

```
documento (web o Telegram) -> motor de reglas -> SQLite (lotes + cadena de auditoría)
                                                -> mini-resumen + gráficas
```

## ¿Qué hace exactamente?

1. Subes un CSV de registros de descarte agroindustrial (mismo esquema del
   dataset original: `material_type`, `intended_use`, `volume_kg`,
   `moisture_pct`, `ph`, `fiber_pct`, `contaminants_ppm`, etc.) — por la web
   o enviándolo al bot de Telegram.
2. El motor de reglas (`governance/rules_engine/`) evalúa cada fila contra
   9 reglas de gobernanza (trazabilidad, bioseguridad, volumen, fechas,
   greenwashing...) y calcula un `risk_score` de 0 a 100.
3. Cada registro se clasifica como `CONFIABLE`, `REQUIERE_REVISION_HUMANA` o
   `NO_APTO_PARA_IA_O_B2B` (una fila con formato inválido se marca como
   `ERROR_PROCESAMIENTO` en vez de tumbar todo el archivo).
4. Se guarda el lote en SQLite y se encadena un evento de auditoría
   (`event_hash` = hash del evento anterior + lo nuevo), igual que en el
   proyecto original — verificable en `/audit/verify/`.
5. Se genera un **mini-resumen** de texto y **dos gráficas** (distribución de
   riesgo + reglas más activadas), iguales en la web y en Telegram porque
   usan la misma función (`governance/charts.py`).

## Estructura

```
agro_governance_unified/
├── config/                  # settings, urls, wsgi/asgi de Django
├── governance/
│   ├── rules_engine/         # rules.py, risk.py, validator.py, hash_utils.py
│   │                         # (puerto directo de la lógica de agro_ai_governance_pro)
│   ├── management/commands/run_telegram_bot.py   # el bot de Telegram
│   ├── models.py             # UploadBatch, ValidationRecord, AuditEvent
│   ├── views.py               # subida web, dashboard, detalle, verificación
│   ├── charts.py              # gráficas PNG compartidas por web y Telegram
│   └── templates/governance/  # upload, dashboard, batch_results, audit_verify
├── sample_data/sample_descartes.csv   # 40 filas de ejemplo para probar ya mismo
├── Dockerfile
├── docker-compose.yml         # servicios "web" y "telegram-bot" (mismo SQLite)
└── requirements.txt
```

## Ejecutar con Docker (recomendado)

```bash
cp .env.example .env
# Edita .env y pon tu TELEGRAM_BOT_TOKEN (te lo da @BotFather en Telegram con /newbot)

docker compose up --build
```

- Plataforma web: http://localhost:8000
- El servicio `telegram-bot` arranca solo (no necesitas exponer puerto).
- Ambos servicios comparten `./data/db.sqlite3` mediante el volumen `./data`.

Si no vas a usar Telegram todavía, deja `TELEGRAM_BOT_TOKEN` vacío: el
servicio `web` funciona igual; el contenedor `telegram-bot` solo imprimirá un
mensaje de error y se detendrá (no rompe la web).

## Ejecutar en local sin Docker

```bash
python -m venv .venv && source .venv/bin/activate   # en Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Abre http://localhost:8000 y sube `sample_data/sample_descartes.csv` para ver
el flujo completo de inmediato.

Para el bot de Telegram (en otra terminal, con el mismo entorno activado):

```bash
python manage.py run_telegram_bot
```

## Crear el bot de Telegram

1. Habla con `@BotFather` en Telegram.
2. Envía `/newbot`, dale un nombre y un username terminado en `bot`.
3. Copia el token que te entrega y pégalo en `.env` como `TELEGRAM_BOT_TOKEN`.
4. Habla con tu bot: `/start`, luego envíale `sample_data/sample_descartes.csv`
   como **archivo** (no como texto).

### Comandos del bot

| Comando | Descripción |
|---|---|
| `/start` | Bienvenida e instrucciones |
| `/ayuda` | Columnas requeridas del CSV |
| `/ultimo` | Resumen del último lote de este chat |
| `/lotes` | Últimos 5 lotes con enlaces |
| `/registro ID` | Buscar un registro por ID |
| `/catalogo` | Reglas de gobernanza |

Al enviar un CSV verás progreso en tiempo real, botones para analítica/registros,
y una alerta si más del 20 % del lote es no apto.

## Endpoints / vistas web

| Vista | Uso |
|---|---|
| `GET /` | Subir un CSV y ver el catálogo de reglas |
| `GET /dashboard/` | Historial de lotes (web + Telegram) |
| `GET /batch/<id>/` | Mini-resumen + gráficas + detalle de un lote |
| `GET /audit/verify/` | Verifica que la cadena de hashes no fue alterada |
| `GET /admin/` | Admin de Django (crea un superusuario con `manage.py createsuperuser`) |

## Pruebas

```bash
python manage.py test governance
```

Cubre los casos principales del motor de reglas: registro limpio, fila mal
formada (no tumba el lote), material desconocido, uso de alto riesgo sin
certificado.

## Diferencias frente al proyecto original (FastAPI)

- **Backend**: FastAPI + SQL crudo → Django + ORM (mismas tablas, mismo
  concepto de cadena de hashes).
- **Persistencia**: SQLite vía `sqlite3` crudo → SQLite vía Django ORM.
- **Entradas**: solo API REST/CSV → web (vistas Django) **y** Telegram, ambas
  escribiendo en la misma base y la misma cadena de auditoría.
- **Salida**: JSON → mini-resumen en lenguaje natural + dos gráficas PNG
  (idénticas en ambos canales).
- Se quitó el frontend en Next.js; la interfaz web ahora son vistas de
  Django con plantillas propias.

## Limitaciones conocidas (próximos pasos)

- Por ahora solo se aceptan archivos `.csv` (no `.xlsx` ni PDF).
- No hay autenticación de usuarios en la web (pensado como demo/MVP).
- El bot de Telegram corre con *long polling*; para producción real conviene
  un *webhook* detrás de HTTPS.
- El motor de reglas es el mismo "ruleset-2026-06" del proyecto original;
  para producción habría que versionarlo y exponer un endpoint de catálogo
  versionado, como ya hacía la API en FastAPI.
