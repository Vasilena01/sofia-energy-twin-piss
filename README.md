# Urban Digital Twin — Energy & Solar Potential

Проектът е реализация на Домашна работа 3 за модула **Цифрови двойници**. Изгражда
Urban Digital Twin за пилотен район в София, който:

1. Оценява годишното енергийно потребление на всяка сграда.
2. Оценява годишния соларен добив от покривни PV системи.
3. Позволява what-if сценарии за саниране и за PV инсталация.
4. Предлага бюджетна оптимизация (knapsack) и многокритериално класиране (TOPSIS).

## Технологии

- **Данни и ETL:** OSMnx, GeoPandas, Pandas, GDAL, requests → Open-Meteo.
- **База данни:** PostgreSQL 16 + PostGIS 3.4 (SQLAlchemy 2 + GeoAlchemy2).
- **Backend:** FastAPI + Pydantic.
- **Оптимизация:** Pyomo (CBC solver) + scikit-criteria (TOPSIS).
- **Frontend:** Streamlit + pydeck (2.5D карта).
- **DevOps:** Docker Compose, pytest, ruff, GitHub Actions.

## Структура

```
Implementation/
├── docker-compose.yml
├── .env.example
├── api/                  # FastAPI backend
│   ├── main.py
│   ├── routers/          # buildings · simulate · optimize · scenarios · export
│   ├── services/         # energy · pv · scenarios · optimize
│   ├── models/           # orm + schemas
│   └── core/             # config · db · security
├── ui/                   # Streamlit frontend
│   └── app.py
├── etl/                  # OSM · Open-Meteo · typology · base compute
├── db/init.sql           # PostGIS extension
├── data/typology.csv     # TABULA/НСИ-подобна типология
└── tests/                # pytest
```

## Пускане

Нужен е **Docker Desktop** (или docker + docker compose на Linux).

```bash
cd Implementation
cp .env.example .env    # опционално — по подразбиране всичко работи
docker compose up --build
```

При първо стартиране услугата `init-data` ще:

1. Създаде схемата.
2. Зареди типологията от `data/typology.csv`.
3. Свали сградите от OpenStreetMap за района от `PILOT_PLACE` (по подразбиране „Лозенец, София").
4. Свали годишния климат от Open-Meteo.
5. Изчисли базовите стойности на потребление и PV добив за всяка сграда.

Отвори в браузъра:

- **UI (Streamlit):** http://localhost:8501
- **API (Swagger UI):** http://localhost:8000/docs
- **Здравен чек:** http://localhost:8000/health

## Какво да направиш, за да провериш, че всичко работи

1. Отвори http://localhost:8501.
2. В страничната лента натисни **„🔄 Презареди картата"**. Трябва да видиш сгради на картата, оцветени по избрания индикатор. Задържи мишката над сграда — показва се тултип с числата.
3. Отиди в таб **„🏢 Детайл на сграда"**, въведи ID от таблицата, натисни бутона — виждаш потребление, PV потенциал, разход, CO₂.
4. Отиди в таб **„⚙️ Сценарии"**, пусни сценарий за саниране (напр. 35% подобрение). Таблицата показва спестяванията в € и CO₂.
5. Отиди в таб **„🎯 Бюджет"**, задай 1 500 000 €, цел „спестени €/год", натисни бутона. Трябва да върне класиран списък със сгради.
6. В таб **„📤 Експорт"** натисни CSV — трябва да се свали файл с резултатите.
7. Отвори http://localhost:8000/docs — виждаш автоматичната документация на API-то.

## Промяна на пилотния район

Смени `PILOT_PLACE` в `.env` (напр. `"Mladost, Sofia, Bulgaria"`) и пусни наново:

```bash
docker compose run --rm init-data
```

## Тестове

```bash
# локално:
pip install -r api/requirements.txt
pytest -q
# или в контейнера на API:
docker compose exec api pytest -q
```

## Проследимост до изискванията от HW1

| FR     | Покрито от                                                       |
|--------|------------------------------------------------------------------|
| FR-01  | `etl/load_osm.py` + таблица `buildings`                          |
| FR-02  | `etl/load_meteo.py` + таблица `climate`                          |
| FR-03  | `etl/load_typology.py` + `data/typology.csv`                     |
| FR-04  | pydeck extruded 3D view (LoD1) в `ui/app.py`                     |
| FR-05  | `api/services/energy.py` + `etl/compute_base.py`                 |
| FR-06  | `api/services/pv.py`                                             |
| FR-07  | `api/services/scenarios.py` + `/simulate/retrofit`, `/simulate/pv` |
| FR-08  | `api/services/optimize.py` (Pyomo + scikit-criteria) + `/optimize` |
| FR-09  | Streamlit UI (карта, филтри, детайл)                             |
| FR-10  | FastAPI `/docs` + `/export?format=csv|geojson`                   |

## Лицензи

Код: MIT. Данни: OSM (ODbL), Open-Meteo (CC BY 4.0), НСИ (open data).
