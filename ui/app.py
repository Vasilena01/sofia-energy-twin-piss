"""Streamlit entrypoint — Urban Digital Twin UI (на български)."""
from __future__ import annotations

import os

import pandas as pd
import pydeck as pdk
import streamlit as st

from ui.components import api_client as api

st.set_page_config(page_title="Цифров двойник — сгради", layout="wide")

# --- Session state ---
if "features" not in st.session_state:
    st.session_state.features = []
if "selected_id" not in st.session_state:
    st.session_state.selected_id = None
if "last_scenario" not in st.session_state:
    st.session_state.last_scenario = None
if "last_optimize" not in st.session_state:
    st.session_state.last_optimize = None


# --- Sidebar ---
st.sidebar.title("🏙️ Цифров двойник")
st.sidebar.caption("Енергия и соларен потенциал на сгради")

if not api.health():
    st.sidebar.error("API не отговаря. Провери `docker compose logs api`.")
else:
    st.sidebar.success("API: онлайн")

# --- Area picker ---
SOFIA_DISTRICTS = [
    "Lozenets, Sofia, Bulgaria",
    "Mladost, Sofia, Bulgaria",
    "Lyulin, Sofia, Bulgaria",
    "Studentski Grad, Sofia, Bulgaria",
    "Krasno Selo, Sofia, Bulgaria",
    "Oborishte, Sofia, Bulgaria",
    "Sredets, Sofia, Bulgaria",
    "Triaditsa, Sofia, Bulgaria",
    "Vazrazhdane, Sofia, Bulgaria",
    "Krasna Polyana, Sofia, Bulgaria",
    "Izgrev, Sofia, Bulgaria",
    "Poduyane, Sofia, Bulgaria",
    "Slatina, Sofia, Bulgaria",
    "Iskar, Sofia, Bulgaria",
    "Serdika, Sofia, Bulgaria",
    "Ilinden, Sofia, Bulgaria",
    "Nadezhda, Sofia, Bulgaria",
    "Vrabnitsa, Sofia, Bulgaria",
    "Ovcha Kupel, Sofia, Bulgaria",
    "Boyana, Sofia, Bulgaria",
    "Dragalevtsi, Sofia, Bulgaria",
    "Simeonovo, Sofia, Bulgaria",
    "Vitosha, Sofia, Bulgaria",
    "Pancharevo, Sofia, Bulgaria",
    "Novi Iskar, Sofia, Bulgaria",
    "Bankya, Sofia, Bulgaria",
    "Kremikovtsi, Sofia, Bulgaria",
    "Sofia, Bulgaria",
    "Plovdiv, Bulgaria",
    "Varna, Bulgaria",
    "Burgas, Bulgaria",
]

st.sidebar.divider()
st.sidebar.subheader("📍 Избор на район")
chosen = st.sidebar.selectbox(
    "Квартал / град",
    options=SOFIA_DISTRICTS,
    index=0,
    help="Избери от списъка или въведи име в търсачката. Поддържат се всички имена, разпознаваеми от Nominatim.",
)
custom = st.sidebar.text_input("…или въведи собствен", value="", placeholder="напр. Geo Milev, Sofia, Bulgaria")
place_to_load = (custom or "").strip() or chosen

admin_token = st.sidebar.text_input("Admin token", value="change-me", type="password")

col_a, col_b = st.sidebar.columns(2)
if col_a.button("🔁 Презареди района", use_container_width=True):
    try:
        res = api.reload_area(place_to_load, admin_token)
        st.session_state.last_reload_place = res.get("place")
        st.sidebar.success(f"Стартирано зареждане на: {res.get('place')}")
    except Exception as e:
        st.sidebar.error(f"Грешка: {e!r}")

if col_b.button("⏱ Статус", use_container_width=True):
    try:
        s = api.admin_status()
        st.sidebar.info(
            f"Район: {s.get('last_place') or '—'}\n\n"
            f"Статус: {s.get('last_status')}\n\n"
            f"Тече ли: {s.get('running')}\n\n"
            f"Грешка: {s.get('last_error') or '—'}"
        )
    except Exception as e:
        st.sidebar.error(f"Грешка: {e!r}")

st.sidebar.divider()
use_filter = st.sidebar.selectbox(
    "Тип сграда (филтър)",
    options=["(всички)", "residential", "school", "office", "hospital", "public"],
    index=0,
)
indicator = st.sidebar.selectbox(
    "Индикатор за оцветяване",
    options=["energy_kwh_y", "pv_kwh_y", "cost_eur_y", "co2_kg_y"],
    index=0,
)
if st.sidebar.button("🔄 Презареди картата", use_container_width=True):
    try:
        data = api.list_buildings(
            use_type=None if use_filter == "(всички)" else use_filter
        )
        st.session_state.features = data.get("features", [])
        st.sidebar.success(f"Заредени {len(st.session_state.features)} сгради")
    except Exception as e:
        st.sidebar.error(f"Грешка: {e!r}")


# --- Tabs ---
tab_map, tab_detail, tab_scen, tab_opt, tab_exp = st.tabs(
    ["🗺️ Карта", "🏢 Детайл на сграда", "⚙️ Сценарии", "🎯 Бюджет", "📤 Експорт"]
)


def _features_to_df() -> pd.DataFrame:
    rows = []
    for f in st.session_state.features:
        geom = f.get("geometry") or {}
        coords = []
        if geom.get("type") == "Polygon":
            coords = geom["coordinates"][0] if geom["coordinates"] else []
        elif geom.get("type") == "MultiPolygon":
            coords = (geom["coordinates"][0][0] if geom["coordinates"] else [])
        p = f.get("properties", {})
        p["coordinates"] = coords
        rows.append(p)
    return pd.DataFrame(rows)


with tab_map:
    df = _features_to_df()
    if df.empty:
        st.info("Натисни бутона Презареди картата в страничната лента.")
    else:
        st.subheader(f"Сгради: {len(df)}")
        vals = df[indicator].dropna()
        vmin, vmax = (float(vals.min()), float(vals.max())) if not vals.empty else (0.0, 1.0)

        def _color(v):
            if v is None or vmax == vmin:
                return [160, 160, 160, 180]
            t = (float(v) - vmin) / (vmax - vmin)
            # green -> yellow -> red
            r = int(255 * t)
            g = int(255 * (1.0 - abs(t - 0.5) * 2))
            return [r, max(0, min(255, g)), 60, 200]

        df["fill"] = df[indicator].apply(_color)
        df["elevation"] = (df["floors"].fillna(3).astype(float)) * 3.0

        # mean centroid
        lon = (
            df["coordinates"]
            .apply(lambda c: c[0][0] if c else None)
            .dropna()
            .mean()
        )
        lat = (
            df["coordinates"]
            .apply(lambda c: c[0][1] if c else None)
            .dropna()
            .mean()
        )

        view = pdk.ViewState(latitude=lat or 42.68, longitude=lon or 23.33, zoom=14, pitch=45)
        layer = pdk.Layer(
            "PolygonLayer",
            data=df.to_dict("records"),
            get_polygon="coordinates",
            get_fill_color="fill",
            get_elevation="elevation",
            extruded=True,
            pickable=True,
            auto_highlight=True,
        )
        tooltip = {
            "html": "<b>Сграда #{id}</b><br/>"
                    "Тип: {use_type}<br/>"
                    "Етажи: {floors}<br/>"
                    "Потребление: {energy_kwh_y} kWh/год<br/>"
                    "PV потенциал: {pv_kwh_y} kWh/год<br/>"
                    "Разход: {cost_eur_y} €/год<br/>"
                    "CO₂: {co2_kg_y} kg/год",
        }
        st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view, tooltip=tooltip))

        st.caption(f"Диапазон на {indicator}: {vmin:,.0f} … {vmax:,.0f}")

        with st.expander("Таблица със сгради"):
            st.dataframe(
                df[
                    [
                        "id",
                        "use_type",
                        "floors",
                        "floor_area_m2",
                        "roof_area_m2",
                        "energy_kwh_y",
                        "pv_kwh_y",
                        "cost_eur_y",
                        "co2_kg_y",
                    ]
                ].sort_values(indicator, ascending=False),
                use_container_width=True,
                hide_index=True,
            )


with tab_detail:
    bid = st.number_input("ID на сграда", min_value=1, step=1, value=st.session_state.selected_id or 1)
    if st.button("Покажи детайл"):
        try:
            d = api.get_building(int(bid))
            st.session_state.selected_id = int(bid)
            c1, c2, c3 = st.columns(3)
            c1.metric("Потребление (kWh/год)", f"{d['energy_kwh_y']:,.0f}" if d.get("energy_kwh_y") else "—")
            c2.metric("PV потенциал (kWh/год)", f"{d['pv_kwh_y']:,.0f}" if d.get("pv_kwh_y") else "—")
            c3.metric("Разход (€/год)", f"{d['cost_eur_y']:,.2f}" if d.get("cost_eur_y") else "—")

            c4, c5, c6 = st.columns(3)
            c4.metric("CO₂ (kg/год)", f"{d['co2_kg_y']:,.0f}" if d.get("co2_kg_y") else "—")
            c5.metric("Етажи", d.get("floors") or "—")
            c6.metric("Площ (m²)", f"{d.get('floor_area_m2'):,.0f}" if d.get("floor_area_m2") else "—")
            st.json(d)
        except Exception as e:
            st.error(f"Грешка: {e!r}")


with tab_scen:
    st.subheader("What-if сценарии")
    kind = st.radio("Тип интервенция", ["retrofit", "pv"], horizontal=True)

    ids_str = st.text_input(
        "ID на сгради (разделени със запетая, празно = всички)",
        value=str(st.session_state.selected_id or ""),
    )
    building_ids = None
    if ids_str.strip():
        try:
            building_ids = [int(x.strip()) for x in ids_str.split(",") if x.strip()]
        except ValueError:
            st.error("Невалиден списък с ID-та.")

    if kind == "retrofit":
        impr = st.slider("Намаление на потреблението", 0.0, 0.9, 0.35, 0.05)
        cost = st.number_input("Инвестиция (€/m² обвивка)", min_value=0.0, value=80.0)
        if st.button("Пусни симулацията", key="run_retro"):
            try:
                res = api.simulate_retrofit(building_ids, impr, cost)
                st.session_state.last_scenario = {"kind": "retrofit", "result": res}
                df = pd.DataFrame(res)
                st.dataframe(df, use_container_width=True, hide_index=True)
                if not df.empty:
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Общо спестени kWh/год", f"{df['saved_kwh_y'].sum():,.0f}")
                    c2.metric("Общо спестени €/год", f"{df['saved_eur_y'].sum():,.2f}")
                    c3.metric("Общо избегнати CO₂ (kg/год)", f"{df['saved_co2_kg_y'].sum():,.0f}")
            except Exception as e:
                st.error(f"Грешка: {e!r}")
    else:
        cov = st.slider("Покриване на покрива", 0.0, 1.0, 0.6, 0.05)
        if st.button("Пусни симулацията", key="run_pv"):
            try:
                res = api.simulate_pv(building_ids, cov)
                st.session_state.last_scenario = {"kind": "pv", "result": res}
                df = pd.DataFrame(res)
                st.dataframe(df, use_container_width=True, hide_index=True)
                if not df.empty:
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Общо PV добив kWh/год", f"{df['pv_kwh_y'].sum():,.0f}")
                    c2.metric("Общо спестени €/год", f"{df['saved_eur_y'].sum():,.2f}")
                    c3.metric("Обща инсталирана мощност (kWp)", f"{df['installed_kwp'].sum():,.1f}")
            except Exception as e:
                st.error(f"Грешка: {e!r}")

    st.divider()
    st.subheader("Запазени сценарии")
    sc_name = st.text_input("Име на сценария")
    if st.button("Запази текущата настройка"):
        params = (
            {"improvement_pct": impr, "unit_cost_eur_per_m2": cost}
            if kind == "retrofit"
            else {"roof_coverage": cov}
        )
        try:
            api.create_scenario(sc_name or f"Сценарий {kind}", kind, params)
            st.success("Запазен.")
        except Exception as e:
            st.error(f"Грешка: {e!r}")
    try:
        scens = api.list_scenarios()
        if scens:
            st.dataframe(pd.DataFrame(scens), use_container_width=True, hide_index=True)
    except Exception:
        pass


with tab_opt:
    st.subheader("Бюджетна оптимизация")
    kind = st.radio("Тип интервенция", ["retrofit", "pv"], horizontal=True, key="opt_kind")
    budget = st.number_input("Бюджет (€)", min_value=0.0, value=1_500_000.0, step=10_000.0)
    objective = st.selectbox(
        "Цел",
        options=["saved_eur", "saved_kwh", "saved_co2"],
        format_func=lambda s: {
            "saved_eur": "Максимум спестени €/год",
            "saved_kwh": "Максимум спестени kWh/год",
            "saved_co2": "Максимум избегнати kg CO₂/год",
        }[s],
    )

    if kind == "retrofit":
        impr = st.slider("Намаление на потреблението", 0.0, 0.9, 0.35, 0.05, key="opt_impr")
        cost = st.number_input("Инвестиция (€/m²)", min_value=0.0, value=80.0, key="opt_cost")
        params = {"improvement_pct": impr, "unit_cost_eur_per_m2": cost}
    else:
        cov = st.slider("Покриване на покрива", 0.0, 1.0, 0.6, 0.05, key="opt_cov")
        params = {"roof_coverage": cov}

    if st.button("Намери оптималния портфейл"):
        try:
            res = api.optimize(budget, objective, kind, params)
            st.session_state.last_optimize = res
            st.success(
                f"Избрани {len(res['selected'])} сгради. "
                f"Инвестиция: {res['total_investment_eur']:,.2f} €. "
                f"Обща полза: {res['total_benefit']:,.2f}."
            )
            st.dataframe(
                pd.DataFrame(res["selected"]),
                use_container_width=True,
                hide_index=True,
            )
        except Exception as e:
            st.error(f"Грешка: {e!r}")


with tab_exp:
    st.subheader("Експорт")
    base = os.getenv("API_BASE_URL", "http://localhost:8000")
    st.markdown(f"- 📄 [CSV]({base}/export?format=csv)")
    st.markdown(f"- 🗺️ [GeoJSON]({base}/export?format=geojson)")
    st.markdown(f"- 📘 [OpenAPI / Swagger UI]({base}/docs)")
