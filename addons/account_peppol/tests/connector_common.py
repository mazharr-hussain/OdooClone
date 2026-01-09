from unittest.mock import patch
from urllib.parse import quote_plus

from odoo.tests.common import HttpCase


class ConnectorCommon(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['ir.config_parameter'].sudo().set_param('account_peppol.edi.mode', 'test')

    def _mock_call_peppol_proxy(self, return_value):
        return patch('odoo.addons.account_peppol.models.account_edi_proxy_user.Account_Edi_Proxy_ClientUser._call_peppol_proxy', return_value=return_value)

    def _mock_can_connect(self, with_auth=False):
        auth_vals = {
            'available_auths': {
                'itsme': {'authorization_url': 'test_authorization_url'},
            },
        } if with_auth else {}
        can_connect_vals = {
            'auth_required': with_auth,
            **auth_vals,
        }
        return patch('odoo.addons.account_peppol.wizard.peppol_registration.PeppolIAPConnector.can_connect', return_value=can_connect_vals)

    def _mock_connect(self, success=True, peppol_state='smp_registration', id_client='test_id_client'):
        if success:
            vals = {'id_client': id_client, 'refresh_token': 'test_refresh_token', 'peppol_state': peppol_state}
        else:
            vals = {'error': {'code': 208, 'message': 'The Authentication failed.'}}
        return patch(
            'odoo.addons.account_peppol.wizard.peppol_registration.PeppolIAPConnector.create_connection',
            return_value=vals,
        )

    def _mock_participant_status(self, peppol_state='receiver'):
        return self._mock_call_peppol_proxy(return_value={'peppol_state': peppol_state})

    def _mock_update_user(self):
        return self._mock_call_peppol_proxy(return_value={})

    def _mock_register_sender_as_receiver(self):
        return self._mock_call_peppol_proxy(return_value={})

    def _mock_unregister(self):
        return self._mock_call_peppol_proxy(return_value={})

    def _mock_get_services(self):
        return self._mock_call_peppol_proxy(return_value={'services': self.env['res.company']._peppol_supported_document_types()})

    def _mock_lookup_participant(self, peppol_identifier, exists=False):
        if exists:
            vals = {
                'identifier': peppol_identifier,
                'smp_base_url': 'http://example.com/smp',
                'ttl': 60,
                'service_group_url': "http://example.com/smp/iso6523-actorid-upis%3A%3A" + quote_plus(peppol_identifier),
                'services': [],
            }
        else:
            vals = {
                'error': {
                    'code': 'NOT_FOUND',
                    'message': 'no naptr record',
                    'retryable': False,
                },
            }
        return patch(
            'odoo.addons.account_peppol.models.res_partner.ResPartner._peppol_lookup_participant',
            return_value=vals,
        )
