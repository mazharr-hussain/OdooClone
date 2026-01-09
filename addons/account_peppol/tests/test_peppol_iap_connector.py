from unittest.mock import Mock, patch
from urllib.parse import quote_plus

from odoo.tests import tagged

from odoo.addons.account_peppol.tests.connector_common import ConnectorCommon
from odoo.addons.account_peppol.tools.peppol_iap_connector import PeppolIAPConnector


@tagged('-at_install', 'post_install')
class TestPeppolIAPConnector(ConnectorCommon):
    """ Test the PeppolIAPConnector class by mocking requests at the lowest level possible. """

    def _mock_connect_route(self, success=True):
        mock_post = Mock()
        mock_post.status_code = 200
        if success:
            mock_post.return_value.json.return_value = {
                'result': {
                    'id_client': 'test_id_client',
                    'refresh_token': 'test_refresh_token',
                    'peppol_state': 'smp_registration',
                }
            }
        else:
            mock_post.return_value.json.return_value = {
                'error': {
                    'code': 208,
                    'message': 'The Authentication failed.'
                },
            }
        return patch('requests.post', mock_post)

    def _mock_can_connect_route(self, success=True, with_auth=True):
        mock_session = Mock()
        mock_session.status_code = 200
        if success:
            auth_vals = {
                'available_auths': {
                    'itsme': {'authorization_url': 'test_authorization_url'},
                },
            } if with_auth else {}
            mock_session.request.return_value.json.return_value = {
                'auth_required': with_auth,
                **auth_vals,
            }
        else:
            mock_session.request.return_value.json.return_value = {
                'identifier_invalid': {
                    'code': 'IDENTIFIER_NOT_ON_PEPPOL',
                }
            }
        return patch('requests.Session', return_value=mock_session)

    def _mock_lookup(self, peppol_identifier, success=True):
        mock_get = Mock()
        if success:
            mock_get.status_code = 200
            mock_get.return_value.json.return_value = {
                'result': {
                    'identifier': peppol_identifier,
                    'smp_base_url': 'http://example.com/smp',
                    'ttl': 60,
                    'service_group_url': "http://example.com/smp/iso6523-actorid-upis%3A%3A" + quote_plus(peppol_identifier),
                    'services': [],
                }
            }
        else:
            mock_get.status_code = 404
            mock_get.return_value.json.return_value = {
                'error': {
                    'code': 'NOT_FOUND',
                    'message': 'no naptr record',
                    'retryable': False,
                },
            }
        return patch('requests.get', mock_get)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.connector = PeppolIAPConnector('test')

    def test_init_fails_in_demo(self):
        with self.assertRaises(AssertionError):
            PeppolIAPConnector('demo')
        self.assertTrue(self.connector.base_url)

    def test_can_connect(self):
        with self._mock_can_connect_route() as mocked_can_connect:
            connect_vals = self.connector.can_connect(peppol_identifier='test:test', db_uuid='test', connect_token='test')
        mocked_can_connect.assert_called_once()
        self.assertTrue(connect_vals.get('auth_required'))

    def test_create_connection(self):
        with self._mock_connect_route() as mocked_connect:
            res = self.connector.create_connection(
                peppol_identifier='test:test',
                db_uuid='test',
                company=self.env.company,
                public_key='test',
                auth_token='test',
                company_details={'test': 'test'},
            )
        mocked_connect.assert_called_once()
        self.assertEqual(res, {
            'id_client': 'test_id_client',
            'refresh_token': 'test_refresh_token',
            'peppol_state': 'smp_registration',
        })
