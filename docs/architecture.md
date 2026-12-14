# Архитектура (обобщение)

Пет-слойна архитектура:

1. **Източници на данни** — OpenStreetMap, Open-Meteo, НСИ/TABULA CSV.
2. **ETL** — скриптове в `etl/`, стартират се в услугата `init-data`.
3. **Съхранение** — PostgreSQL + PostGIS (услуга `db`).
4. **Backend / услуги** — FastAPI в услугата `api`, модули в `api/services/`.
5. **Frontend** — Streamlit + pydeck в услугата `ui`.

Диаграма (високо ниво):

```
browser ─http→ ui (Streamlit) ─REST→ api (FastAPI) ─SQL→ db (PostGIS)
                                            ↑
                                      ETL (init-data)
                                            ↓
                              OSM · Open-Meteo · typology.csv
```

Пълното описание е в документа **HW2 — Архитектура, технологии и план за реализация**.

## Ключови решения, взети при имплементацията

- **3D визуализация** — реализирана през `pydeck` (PolygonLayer, extruded) вместо
  CesiumJS + 3D Tiles. Причина: по-бързо pipeline, без нужда от външен Cesium Ion token,
  същият визуален резултат за LoD1.
- **Схема на БД** — създава се директно през SQLAlchemy `Base.metadata.create_all`
  вместо Alembic миграции. Причина: по-кратък път за демо среда; миграциите остават
  бъдещо разширение.
- **Опростен енергиен модел** — без детайлна термодинамика (EnergyPlus).
  Използва се spec_consumption × area × climate_factor (HDD-базиран).
- **Опростена PV формула** — PVGIS стил: `GHI × A_usable × η × PR × f_orient`.
- **TOPSIS fallback** — ако `scikit-criteria` не е наличен или върне грешка,
  се използва прост benefit/cost ранкинг.
