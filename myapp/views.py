"""Views for the GBIF/GeoServer integration."""

from __future__ import annotations

import re
from typing import Optional

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import cache_page
from django.views.decorators.http import require_GET

from .models import Location
from .services import GBIFClient, GeoServerClient, PostgisRepository
from .services.gbif import GBIFClientError
from .services.geoserver import GeoServerClientError
from .services.postgis import PostgisRepositoryError


geoserver_client = GeoServerClient()
gbif_client = GBIFClient()
postgis_repo = PostgisRepository()

POSTGIS_IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
GEOSERVER_IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_:.]*$")


def map_view(request):
    return render(request, 'myapp/map_view.html')


def index(request):
    return render(request, 'myapp/index.html')


def about(request):
    return render(request, 'myapp/about.html')


def conservation_effort(request):
    return render(request, 'myapp/conservation_effort.html')


def documentation(request):
    return render(request, 'myapp/documentation.html')


def species(request):
    return render(request, 'myapp/species.html')


def newsletter(request):
    return render(request, 'myapp/newsletter.html')


@require_GET
def get_locations(request):
    locations = Location.objects.all()
    features = [location.to_geojson() for location in locations]
    return JsonResponse({"type": "FeatureCollection", "features": features})


@require_GET
@cache_page(60)
def list_geoserver_layers(request):
    try:
        layers = geoserver_client.list_layers()
        return JsonResponse(layers)
    except GeoServerClientError as exc:
        return _json_error(str(exc), status=502)


@require_GET
def list_postgis_layers(request):
    try:
        layers = postgis_repo.list_layers()
        return JsonResponse({"layers": layers})
    except PostgisRepositoryError as exc:
        return _json_error(str(exc), status=500)


@require_GET
def get_postgis_layer_properties(request):
    layer_name = request.GET.get('layer')
    if not layer_name:
        return _json_error("layer parameter is required")
    if not POSTGIS_IDENTIFIER_PATTERN.match(layer_name):
        return _json_error("Invalid layer name")
    try:
        properties = [
            column for column in postgis_repo.list_columns(layer_name)
            if column != 'geom'
        ]
        return JsonResponse({"properties": properties})
    except PostgisRepositoryError as exc:
        return _json_error(str(exc), status=500)


@require_GET
@cache_page(60)
def get_geoserver_layer_properties(request):
    layer_name = request.GET.get('layer')
    if not layer_name:
        return _json_error("layer parameter is required")
    if not GEOSERVER_IDENTIFIER_PATTERN.match(layer_name):
        return _json_error("Invalid layer name")
    try:
        properties = geoserver_client.get_layer_attribute_names(layer_name)
        return JsonResponse({"properties": properties})
    except GeoServerClientError as exc:
        return _json_error(str(exc), status=502)


@require_GET
def get_postgis_layer(request):
    layer_name = request.GET.get('layer')
    if not layer_name:
        return _json_error("layer parameter is required")
    if not POSTGIS_IDENTIFIER_PATTERN.match(layer_name):
        return _json_error("Invalid layer name")
    try:
        data = postgis_repo.load_features(layer_name)
        return JsonResponse(data)
    except PostgisRepositoryError as exc:
        return _json_error(str(exc), status=500)


@require_GET
def spatial_query(request):
    layer_name = request.GET.get('layer')
    property_name = request.GET.get('property')
    value = request.GET.get('value')
    if not layer_name or not property_name or not value:
        return _json_error("layer, property, and value are required")
    if not POSTGIS_IDENTIFIER_PATTERN.match(layer_name):
        return _json_error("Invalid layer name")
    if not POSTGIS_IDENTIFIER_PATTERN.match(property_name):
        return _json_error("Invalid property name")
    try:
        data = postgis_repo.run_property_query(layer_name, property_name, value)
        return JsonResponse(data)
    except PostgisRepositoryError as exc:
        return _json_error(str(exc), status=500)


@require_GET
def geoserver_ccq(request):
    layer_name = request.GET.get('layer')
    property_name = request.GET.get('property')
    value = request.GET.get('value')
    if not layer_name or not property_name or not value:
        return _json_error("layer, property, and value are required")
    if not GEOSERVER_IDENTIFIER_PATTERN.match(layer_name):
        return _json_error("Invalid layer name")
    if not GEOSERVER_IDENTIFIER_PATTERN.match(property_name):
        return _json_error("Invalid property name")

    cql_filter = _build_cql_filter(property_name, value)
    try:
        data = geoserver_client.run_cql_query(layer_name=layer_name, cql_filter=cql_filter)
        return JsonResponse(data)
    except GeoServerClientError as exc:
        return _json_error(str(exc), status=502)


@require_GET
def get_property_values(request):
    layer_name = request.GET.get('layer')
    property_name = request.GET.get('property')
    if not layer_name or not property_name:
        return _json_error("layer and property are required")
    if not POSTGIS_IDENTIFIER_PATTERN.match(layer_name):
        return _json_error("Invalid layer name")
    if not POSTGIS_IDENTIFIER_PATTERN.match(property_name):
        return _json_error("Invalid property name")
    try:
        values = postgis_repo.list_property_values(layer_name, property_name)
        return JsonResponse({"values": values})
    except PostgisRepositoryError as exc:
        return _json_error(str(exc), status=500)


@require_GET
@cache_page(60 * 5)
def get_occurrences_data(request):
    country = request.GET.get('country')
    year_from = _parse_int(request.GET.get('year_from') or request.GET.get('yearFrom'))
    year_to = _parse_int(request.GET.get('year_to') or request.GET.get('yearTo'))
    taxon_key = request.GET.get('taxon_key') or request.GET.get('taxonKey')
    limit = _parse_int(request.GET.get('limit')) or 300
    try:
        data = gbif_client.search_occurrences(
            country=country,
            year_from=year_from,
            year_to=year_to,
            taxon_key=taxon_key,
            limit=limit,
        )
        return JsonResponse(data)
    except GBIFClientError as exc:
        return _json_error(str(exc), status=502)


@require_GET
@cache_page(60 * 10)
def get_gbif_species_data(request):
    dataset_key = request.GET.get('dataset_key') or gbif_client.invasive_dataset_key
    if not dataset_key:
        return _json_error("dataset_key parameter is required")
    country = request.GET.get('country')
    limit = _parse_int(request.GET.get('limit')) or 500
    try:
        data = gbif_client.search_occurrences(
            dataset_key=dataset_key,
            country=country,
            limit=limit,
            apply_default_country=bool(country),
            establishmentMeans=request.GET.get('establishment_means'),
        )
        return JsonResponse(data)
    except GBIFClientError as exc:
        return _json_error(str(exc), status=502)


def _parse_int(value: Optional[str]) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _build_cql_filter(property_name: str, value: str) -> str:
    safe_value = value.replace("'", "''")
    return f"{property_name}='{safe_value}'"


def _json_error(message: str, *, status: int = 400) -> JsonResponse:
    return JsonResponse({"error": message}, status=status)