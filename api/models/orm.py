"""SQLAlchemy ORM models matching the HW2 data model."""
from __future__ import annotations

from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from api.core.db import Base


class Typology(Base):
    __tablename__ = "typology"

    id = Column(Integer, primary_key=True)
    period = Column(String(32), nullable=False)
    use_type = Column(String(32), nullable=False)
    spec_consumption_kwh_m2y = Column(Float, nullable=False)
    u_wall = Column(Float)
    u_roof = Column(Float)
    u_window = Column(Float)
    notes = Column(Text)


class Building(Base):
    __tablename__ = "buildings"

    id = Column(Integer, primary_key=True)
    osm_id = Column(String(64), index=True)
    geom = Column(Geometry("POLYGON", srid=4326), nullable=False)
    height_m = Column(Float)
    floors = Column(Integer)
    use_type = Column(String(32), index=True)
    floor_area_m2 = Column(Float)
    roof_area_m2 = Column(Float)
    year_built = Column(Integer)
    typology_id = Column(Integer, ForeignKey("typology.id"), nullable=True)

    typology = relationship("Typology", lazy="joined")


class Climate(Base):
    __tablename__ = "climate"

    id = Column(Integer, primary_key=True)
    lon = Column(Float, nullable=False)
    lat = Column(Float, nullable=False)
    year = Column(Integer, nullable=False)
    ghi_annual_kwh_m2 = Column(Float, nullable=False)
    t_avg_c = Column(Float)
    hdd_18 = Column(Float)
    cdd_26 = Column(Float)


class Scenario(Base):
    __tablename__ = "scenarios"

    id = Column(Integer, primary_key=True)
    name = Column(String(128), nullable=False)
    kind = Column(String(16), nullable=False)  # retrofit | pv
    params_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Result(Base):
    __tablename__ = "results"

    id = Column(Integer, primary_key=True)
    building_id = Column(Integer, ForeignKey("buildings.id"), nullable=False, index=True)
    scenario_id = Column(Integer, ForeignKey("scenarios.id"), nullable=True, index=True)
    energy_kwh_y = Column(Float)
    pv_kwh_y = Column(Float)
    cost_eur_y = Column(Float)
    co2_kg_y = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
