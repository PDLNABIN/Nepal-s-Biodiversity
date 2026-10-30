from django.urls import path
from . import views

urlpatterns = [
    # Core Application Views
    path('', views.index, name='index'),
    path('map_view/', views.map_view, name='map_view'),
    path('about/', views.about, name='about'),
    path('conservation_effort/', views.conservation_effort, name='conservation_effort'),
    path('documentation/', views.documentation, name='documentation'),
    path('species/', views.species, name='species'),
    path('newsletter/', views.newsletter, name='newsletter'),

    # Local Spatial Storage (SQLite)
    path('get_locations/', views.get_locations, name='get_locations'),

    # Biodiversity Data Providers
    path('get_occurrences_data/', views.get_occurrences_data, name='get_occurrences_data'),
    path('get_gbif_species_data/', views.get_gbif_species_data, name='get_gbif_species_data'),

    # Scientific Analytics APIs
    path('api/protected_areas/', views.get_protected_areas_view, name='api_protected_areas'),
    path('api/transboundary_corridors/', views.get_transboundary_corridors_view, name='api_transboundary_corridors'),
    path('api/indian_border_districts/', views.get_indian_border_districts_view, name='api_indian_border_districts'),
    path('api/indian_border_occurrences/', views.get_indian_border_occurrences_view, name='api_indian_border_occurrences'),
    path('api/curated_species/', views.get_curated_species_list_view, name='api_curated_species'),
    path('api/species_occurrences/', views.get_species_occurrences_view, name='api_species_occurrences'),
    path('api/biodiversity_indices/', views.calculate_biodiversity_indices_view, name='api_biodiversity_indices'),
    path('api/eoo_aoo/', views.calculate_eoo_aoo_view, name='api_eoo_aoo'),
    path('api/altitudinal_zonation/', views.altitudinal_zonation_view, name='api_altitudinal_zonation'),
    path('api/gap_analysis/', views.conservation_gap_analysis_view, name='api_gap_analysis'),
    path('api/connectivity/corridor/', views.corridor_router_view, name='api_corridor_router'),
]
