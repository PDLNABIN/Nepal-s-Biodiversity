"""PostGIS helpers built on Django's connection handling."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from django.conf import settings
from django.db import connections
from psycopg2 import sql

logger = logging.getLogger(__name__)


class PostgisRepositoryError(RuntimeError):
    """Raised when PostGIS queries fail."""


class PostgisRepository:
    def __init__(self, *, alias: str = "default", schema: Optional[str] = None) -> None:
        self.alias = alias
        self.schema = schema or settings.POSTGIS_CONFIG["schema"]

    # Listing helpers -----------------------------------------------------
    def list_layers(self) -> List[str]:
        query = """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = %s
            ORDER BY table_name
        """
        return [row[0] for row in self._fetchall(query, [self.schema])]

    def list_columns(self, table_name: str) -> List[str]:
        query = """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = %s AND table_name = %s
            ORDER BY ordinal_position
        """
        return [row[0] for row in self._fetchall(query, [self.schema, table_name])]

    def list_property_values(self, table_name: str, column_name: str) -> List[Any]:
        statement = sql.SQL(
            """
            SELECT DISTINCT {column}
            FROM {schema}.{table}
            WHERE {column} IS NOT NULL
            ORDER BY {column}
            """
        ).format(
            column=sql.Identifier(column_name),
            schema=sql.Identifier(self.schema),
            table=sql.Identifier(table_name),
        )
        return [row[0] for row in self._fetchall(statement)]

    # Feature helpers -----------------------------------------------------
    def load_features(self, table_name: str) -> Dict[str, Any]:
        return self._execute_feature_collection(
            table_name=table_name,
            where_clause=None,
            params=None,
        )

    def run_property_query(
        self, table_name: str, column_name: str, value: Any
    ) -> Dict[str, Any]:
        where_clause = sql.SQL("WHERE {column} = %s").format(
            column=sql.Identifier(column_name)
        )
        return self._execute_feature_collection(
            table_name=table_name,
            where_clause=where_clause,
            params=[value],
        )

    # Internal helpers ----------------------------------------------------
    def _execute_feature_collection(
        self,
        *,
        table_name: str,
        where_clause: Optional[sql.SQL],
        params: Optional[List[Any]],
    ) -> Dict[str, Any]:
        statement = sql.SQL(
            """
            SELECT jsonb_build_object(
                'type',       'FeatureCollection',
                'features',   COALESCE(jsonb_agg(feature), '[]'::jsonb)
            )
            FROM (
                SELECT jsonb_build_object(
                    'type',       'Feature',
                    'geometry',   ST_AsGeoJSON(geom)::jsonb,
                    'properties', to_jsonb(row) - 'geom'
                ) AS feature
                FROM (
                    SELECT *
                    FROM {schema}.{table}
                    {where}
                ) row
            ) features;
            """
        ).format(
            schema=sql.Identifier(self.schema),
            table=sql.Identifier(table_name),
            where=where_clause or sql.SQL("")
        )
        return self._fetchone(statement, params)[0]

    def _fetchall(self, query: Any, params: Optional[List[Any]] = None) -> List[Any]:
        try:
            with connections[self.alias].cursor() as cursor:
                cursor.execute(query, params)
                return cursor.fetchall()
        except Exception as exc:  # pragma: no cover - relies on DB
            logger.exception("PostGIS query failed: %s", query)
            raise PostgisRepositoryError("PostGIS query failed") from exc

    def _fetchone(self, query: Any, params: Optional[List[Any]] = None) -> Any:
        try:
            with connections[self.alias].cursor() as cursor:
                cursor.execute(query, params)
                return cursor.fetchone()
        except Exception as exc:  # pragma: no cover - relies on DB
            logger.exception("PostGIS query failed: %s", query)
            raise PostgisRepositoryError("PostGIS query failed") from exc


__all__ = ["PostgisRepository", "PostgisRepositoryError"]
