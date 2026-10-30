from django.test import TestCase, Client
import json

class ConnectivityAPITestCase(TestCase):
    def setUp(self):
        self.client = Client()

    def test_valid_corridor_request(self):
        response = self.client.get('/api/connectivity/corridor/', {
            'source_id': 'chitwan_np',
            'target_id': 'bardia_np',
            'guild': 'terai_carnivore'
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data.get('type'), 'FeatureCollection')
        meta = data.get('metadata', {})
        self.assertEqual(meta.get('source_id'), 'chitwan_np')
        self.assertEqual(meta.get('target_id'), 'bardia_np')
        self.assertGreater(meta.get('total_distance_km', 0), 100)
        self.assertGreater(len(data.get('features', [])), 1)

    def test_transboundary_corridor_request(self):
        response = self.client.get('/api/connectivity/corridor/', {
            'source_id': 'chitwan_np',
            'target_id': 'valmiki_tr',
            'guild': 'terai_carnivore'
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get('metadata', {}).get('is_transboundary'))

    def test_missing_parameters_returns_400(self):
        response = self.client.get('/api/connectivity/corridor/', {
            'source_id': 'chitwan_np'
        })
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn('error', data)

    def test_invalid_nodes_returns_400(self):
        response = self.client.get('/api/connectivity/corridor/', {
            'source_id': 'unknown_node_xyz',
            'target_id': 'bardia_np'
        })
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn('error', data)
