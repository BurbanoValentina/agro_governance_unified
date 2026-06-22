# 🌿 Agro AI Governance

> **Plataforma de gobernanza agroalimentaria participativa con IA explicable.**
> Convierte reportes del territorio, señales ciudadanas y evidencia comunitaria en decisiones priorizadas, trazables y auditables — con canal Telegram en tiempo real y dashboard web.

---

## ¿Qué es?

Agro AI Governance es una plataforma open source construida para **decidir, no solo visualizar**. Integra captura ciudadana via Telegram, validación de evidencia con reglas de bioseguridad, análisis inteligente con score de riesgo explicable y auditoría institucional con cadena de hashes inmutable.

**Demo en funcionamiento (Hackathon Internacional · IA para Impacto Territorial — 21/06/2026)**

- ✅ Bot de Telegram operativo — procesa CSVs de 5 000 registros en tiempo real
- ✅ Dashboard web completo — inicio, análisis en vivo, lotes, integridad
- ✅ Cadena de auditoría verificable — 23 eventos registrados, cadena válida
- ✅ Auditoría de Impacto Dispar LATAM — alineada con CONPES 4144 (Colombia, 2025)

---

## Flujo completo del sistema

```mermaid
flowchart TD
    A["👤 Productor / Gestor territorial"] -->|Envía CSV como documento| B["📱 Bot de Telegram\n@MiBotCarito"]
    A -->|Sube CSV por interfaz web| C["🌐 Dashboard Web\nlocalhost:8000"]

    B -->|python-telegram-bot\nlong polling| D["⚙️ Django Backend\nmanagement/commands/\nrun_telegram_bot.py"]
    C -->|POST multipart/form-data| D

    D --> E["🔍 Motor de Reglas\nrules_engine/\nrules.py · risk.py · validator.py"]

    E --> E1["GOV: Trazabilidad · Certificados · Material"]
    E --> E2["BIO: Composición · Contaminantes · Patógenos"]
    E --> E3["VOL · TIME · ENV · DATA"]

    E1 & E2 & E3 --> F["📊 Score de Riesgo 0–100\nClasificación por registro"]

    F --> F1["✅ CONFIABLE"]
    F --> F2["⚠️ REQUIERE REVISIÓN HUMANA"]
    F --> F3["❌ NO APTO / ERROR"]

    F1 & F2 & F3 --> G["🗄️ SQLite · Django ORM\nUploadBatch · ValidationRecord"]

    G --> H["🔐 Cadena de Auditoría\nAuditEvent — hash encadenado\nevent_hash = SHA256(prev_hash + payload)"]

    G --> I["📈 Gráficas PNG\ncharts.py — compartidas\nweb y Telegram"]

    I --> J["📱 Telegram responde:\nResumen · progreso · gráficas\nbotones Analítica / Registros"]
    I --> K["🖥️ Web responde:\nDashboard · Lotes · Integridad"]

    H --> L["🔎 /audit/verify/\nVerificación pública\nde integridad"]
```

---

## Arquitectura de valor

| Capa | Función | Implementación |
|---|---|---|
| **01 · Inteligencia territorial** | Prioriza riesgos con IA explicable | Motor de reglas + score 0–100 + nivel de confianza |
| **02 · Participación ciudadana** | Comunidad conectada | Bot Telegram + interfaz web + canal CSV |
| **03 · Gobernanza verificable** | Audita cada decisión | Cadena de hashes SHA-256 inmutable |
| **04 · Equidad LATAM** | Impacto Dispar < 1.25 | Auditoría CONPES 4144 subgrupos rural/urbano |

---

## Catálogo de reglas de gobernanza

El motor evalúa cada fila del CSV contra 10 reglas clasificadas por severidad:

| Código | Severidad | Descripción |
|---|---|---|
| `GOV-001` | 🟠 high | Trazabilidad de origen ausente |
| `GOV-002` | 🟠 high | Certificado ausente para uso sensible |
| `GOV-003` | 🔴 critical | Tipo de material desconocido |
| `BIO-001` | 🟡 medium | Composición fuera de rango esperado |
| `BIO-002` | 🔴 critical | Umbral de contaminantes superado |
| `BIO-003` | 🔴 critical | Tamizaje de patógenos fallido |
| `VOL-001` | 🟡 medium | Volumen fuera de rango plausible |
| `TIME-001` | 🟡 medium | Inconsistencia temporal |
| `ENV-001` | 🟡 medium | Afirmación de sostenibilidad sin respaldo |
| `DATA-000` | 🔴 critical | Fila no procesable |

Consulta el catálogo completo en Telegram con `/catalogo`.

---

## Bot de Telegram — comandos y flujo

```mermaid
sequenceDiagram
    actor U as Usuario
    participant T as Telegram Bot
    participant D as Django Backend
    participant R as Motor de Reglas
    participant DB as SQLite

    U->>T: /start
    T-->>U: Bienvenida + comandos disponibles

    U->>T: Envía global_food_wastage_dataset.csv (312 KB)
    T->>D: document handler → descarga CSV
    D->>R: procesa fila a fila (5000 registros)
    R-->>D: score + alertas por fila
    D->>T: progreso cada 1000 filas\n"20% · Registros: 1000/5000\nConfiable: 916 · Revisión: 75 · No apto: 9"
    D->>DB: guarda UploadBatch + ValidationRecords + AuditEvent
    D->>T: "100% · Registros: 5000/5000\nConfiable: 4537 · Revisión: 407 · No apto: 56"
    T-->>U: Resumen final + gráficas PNG + botones web

    U->>T: /lotes
    T-->>U: "Tus últimos lotes:\n· #17 global_food_wastage_dataset.csv — 5000 reg.\n  http://localhost:8000/batch/17/"

    U->>T: /catalogo
    T-->>U: Lista completa GOV/BIO/VOL/TIME/ENV/DATA

    U->>T: /registro AGR-00000001
    T-->>U: Score · Clasificación · Alertas activadas
```

### Comandos disponibles

| Comando | Descripción |
|---|---|
| `/start` | Bienvenida e instrucciones |
| `/ayuda` | Columnas requeridas del CSV |
| `/ultimo` | Resumen del último lote procesado |
| `/lotes` | Últimos 5 lotes con enlaces al dashboard |
| `/registro ID` | Detalle de un registro por ID |
| `/catalogo` | Catálogo completo de reglas de gobernanza |

---

## Dashboard web — secciones

```mermaid
flowchart LR
    NAV["🧭 Navegación\nAgro AI Governance"] --> I["🏠 Inicio\n/"]
    NAV --> A["📊 Análisis en vivo\n/upload/"]
    NAV --> L["📦 Lotes\n/dashboard/"]
    NAV --> INT["🔐 Integridad\n/audit/verify/"]

    I --> I1["KPIs territoriales\n94% riesgo · 12 alertas\n8 zonas · 3 canales"]
    I --> I2["Último lote procesado\n+ botones Resumen / Analítica / Registros"]
    I --> I3["Sección: De monitoreo\na gobernanza participativa"]
    I --> I4["Chatbot guía de sección\n(esquina inferior izquierda)"]

    A --> A1["Subida CSV · barra de progreso\nContadores en tiempo real"]
    A --> A2["Tabla de registros\nScore · Clasificación · Alertas · Hash"]

    L --> L1["Historial completo\nOrigen: WEB o TELEGRAM"]
    L --> L2["Vista de lote:\nResumen · Analítica · Registros"]
    L --> L3["Analítica:\nDistribución por clasificación\nParticipación porcentual\nAuditoría de equidad alimentaria"]

    INT --> INT1["Cadena de hashes SHA-256\nevent_hash encadena al anterior"]
    INT --> INT2["Estado: CADENA VÁLIDA\n23 eventos registrados"]
```

### Pantallas implementadas

**Inicio (`/`)** — Hero con propuesta de valor, KPIs en tiempo real (94% riesgo territorial, 12 alertas activas, 8 zonas monitoreadas, 3 canales de reporte), último lote procesado, arquitectura de valor, flujo de participación activa con Auditoría de Impacto Dispar LATAM.

**Análisis en vivo (`/upload/`)** — Carga de CSV con progreso en tiempo real, contadores CONFIABLE / REVISIÓN / NO APTO actualizados cada segundo, tabla de registros ordenada por score descendente.

**Lotes (`/dashboard/`)** — Historial completo con origen (WEB / TELEGRAM), registros, fecha. Cada lote tiene sub-navegación: Resumen → Analítica → Registros.

**Analítica de lote (`/batch/<id>/analytics/`)** — Distribución por clasificación, participación porcentual (gráfica de dona), auditoría de equidad alimentaria con visualizaciones del notebook `food_waste_ai_safety_audit.ipynb`.

**Registros de lote (`/batch/<id>/records/`)** — Tabla con 200 registros de mayor riesgo: score, clasificación, número de alertas, hash de entrada.

**Integridad (`/audit/verify/`)** — Cadena de auditoría SHA-256 encadenada. Cada evento incluye `event_hash` y `previous_hash`. Una alteración en la base de datos invalida la cadena completa.

---

## Esquema del CSV de entrada

```
record_id, material_type, intended_use, volume_kg, moisture_pct, ph,
protein_pct, fiber_pct, contaminants_ppm, aflatoxin_ppb,
collection_date, reported_at
```

**Valores de `intended_use`:** `animal_feed`, `food_ingredient`, `compost`  
**Valores de `material_type`:** `banana_peel`, `citrus_peel`, `coffee_pulp`, ...

> Envía el CSV como **documento** (.csv), no como texto pegado.

---

## Auditoría de Impacto Dispar LATAM

Alineado con **CONPES 4144 (Colombia, 2025)** y el *ASEAN Guide on AI Governance and Ethics*:

- El sistema verifica que el ratio de Impacto Dispar sea **< 1.25** entre subgrupos regionales y poblaciones rurales/urbanas.
- Garantiza equidad en la asignación de recursos agroalimentarios.
- Trazabilidad de cada decisión ante entes institucionales.
- Calibración empírica validada: brecha de cobertura > 10 pp activa revisión.

---

## Estructura del proyecto

```
hackaton/
├── config/                        # settings, urls, wsgi/asgi
├── governance/
│   ├── rules_engine/
│   │   ├── rules.py               # 10 reglas GOV/BIO/VOL/TIME/ENV/DATA
│   │   ├── risk.py                # score 0–100 + clasificación
│   │   ├── validator.py           # validación de esquema CSV
│   │   └── hash_utils.py          # SHA-256 encadenado
│   ├── management/commands/
│   │   └── run_telegram_bot.py    # bot python-telegram-bot
│   ├── models.py                  # UploadBatch · ValidationRecord · AuditEvent
│   ├── views.py                   # vistas web completas
│   ├── charts.py                  # gráficas PNG (web + Telegram)
│   ├── food_waste_charts.py       # analítica de equidad alimentaria
│   └── templates/governance/
│       ├── base.html              # layout + chatbot guía de sección
│       ├── upload.html            # inicio + análisis en vivo
│       ├── dashboard.html         # lotes procesados
│       ├── batch_overview.html    # resumen de lote
│       ├── batch_analytics.html   # analítica + equidad
│       ├── batch_records.html     # registros detallados
│       └── audit_verify.html      # verificación de integridad
├── sample_data/
│   ├── sample_descartes.csv       # 40 filas para prueba inmediata
│   └── food_waste_ai_safety_audit.ipynb  # notebook de auditoría
└── requirements.txt
```

---

## Instalación y ejecución

### Con Docker (recomendado)

```bash
cp .env.example .env
# Edita .env → TELEGRAM_BOT_TOKEN=tu_token_de_botfather

docker compose up --build
```

- Web: http://localhost:8000
- El bot de Telegram arranca automáticamente en el segundo servicio.
- Ambos servicios comparten `./data/db.sqlite3`.

### Sin Docker

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
python manage.py migrate
python manage.py runserver
```

En otra terminal, bot de Telegram:

```bash
python manage.py run_telegram_bot
```

Abre http://localhost:8000 y sube `sample_data/sample_descartes.csv` para ver el flujo completo.

---

## Crear el bot de Telegram

1. Habla con `@BotFather` en Telegram.
2. Envía `/newbot`, dale un nombre y username terminado en `bot`.
3. Copia el token y pégalo en `.env` como `TELEGRAM_BOT_TOKEN`.
4. Habla con tu bot: `/start` → envía `sample_data/sample_descartes.csv` como **archivo**.

---

## Endpoints web

| Ruta | Descripción |
|---|---|
| `GET /` | Inicio: KPIs, último lote, arquitectura de valor |
| `GET /upload/` | Análisis en vivo: subida CSV + progreso |
| `GET /dashboard/` | Historial de lotes (web + Telegram) |
| `GET /batch/<id>/` | Resumen del lote |
| `GET /batch/<id>/analytics/` | Analítica + equidad alimentaria |
| `GET /batch/<id>/records/` | Registros detallados por score |
| `GET /audit/verify/` | Verificación de cadena de integridad |
| `GET /admin/` | Admin Django |

---

## Pruebas

```bash
python manage.py test governance
```

Cubre: registro limpio, fila mal formada (no tumba el lote), material desconocido, uso de alto riesgo sin certificado.

---

## Stack tecnológico

| Componente | Tecnología |
|---|---|
| Backend | Django 4.x + SQLite |
| Bot | python-telegram-bot (long polling) |
| Motor de reglas | Python puro — ruleset-2026-06-django-unificado-v1 |
| Auditoría | SHA-256 encadenado (event_hash + previous_hash) |
| Gráficas | Matplotlib / charts.py |
| Analítica | Notebook Jupyter + food_waste_charts.py |
| Despliegue | Docker + docker-compose |

---

## Repositorios de referencia (benchmark open source)

El proyecto se posiciona como **capa de decisión territorial participativa**, diferenciado de soluciones existentes:

| Repositorio | Similitud | Brecha cubierta por Agro AI |
|---|---|---|
| Ushahidi Platform | 92/100 | IA explicable + gobernanza agroalimentaria |
| Siti OSS / PetaBencana | 90/100 | Dominio agrícola + decisión institucional |
| HOT ChatMap | 86/100 | Motor de priorización + trazabilidad |
| ODK Central | 82/100 | Decision intelligence + canal bot |
| HOT fAIr | 75/100 | Flujo de priorización institucional |

---

## Uso de IA (LLM Statement)

Claude (Anthropic) fue utilizado para asistir en el encuadre del proyecto, redacción de secciones y sugerencias de estructura de código. Todos los resultados cuantitativos, decisiones metodológicas y afirmaciones de política fueron especificados y verificados de forma independiente por el equipo.

---

*Hackathon Internacional · IA para Impacto Territorial · 21 de junio de 2026*  
*Alineado con CONPES 4144 (Colombia, 2025) y ASEAN Guide on AI Governance and Ethics*