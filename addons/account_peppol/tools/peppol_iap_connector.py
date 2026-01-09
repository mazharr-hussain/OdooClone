import logging
import requests
import uuid

from typing import Literal

from odoo import _
from odoo.exceptions import UserError
from odoo.tools.urls import urljoin as url_join

from odoo.addons.account_peppol.exceptions import get_peppol_error_message

_logger = logging.getLogger(__name__)

TIMEOUT = 10
PEPPOL_PROXY_URLS = {
    'prod': 'https://peppol.api.odoo.com',
    'test': 'https://peppol.test.odoo.com',
}


class PeppolIAPConnector:

    def __init__(self, proxy_mode: Literal['prod', 'test']):
        assert proxy_mode in ('prod', 'test')
        self.proxy_mode = proxy_mode
        self.base_url = PEPPOL_PROXY_URLS[proxy_mode]

    def request_public_http(self, method, endpoint, data=None, params=None):
        session = requests.Session()
        session.headers.update({
            'Content-Type': 'application/json',
        })
        url = url_join(self.base_url, endpoint)
        response_vals = {}
        try:
            response = session.request(method, url, json=data, params=params, timeout=TIMEOUT)
            response_vals = response.json()
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            if response_vals:
                raise UserError(get_peppol_error_message(response_vals))
            _logger.debug("Failed to connect to Odoo Peppol Proxy %s, %s", endpoint, e)
            raise UserError(_("Failed to connect to Odoo Peppol Proxy."))
        return response_vals

    def request_public_jsonrpc(self, endpoint, params):
        url = url_join(self.base_url, endpoint)
        payload = {
            'jsonrpc': '2.0',
            'method': 'call',
            'params': params or {},
            'id': uuid.uuid4().hex,
        }
        try:
            response = requests.post(
                url,
                json=payload,
                timeout=TIMEOUT,
                headers={'content-type': 'application/json'},
            )
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            _logger.debug("Failed to connect to Odoo Peppol Proxy %s, %s", endpoint, e)
            raise UserError(_("Failed to connect to Odoo Peppol Proxy."))
        try:
            response = response.json()
        except ValueError:
            raise UserError(_("Invalid JSON response from Odoo Peppol Proxy."))
        if 'error' in response:
            error_vals = response['error']
            _logger.debug("Peppol Proxy Error: %s", error_vals)
            raise UserError(get_peppol_error_message(error_vals))
        return response['result']

    def can_connect(self, peppol_identifier, db_uuid, connect_token):
        params = {'dbuuid': db_uuid, 'peppol_identifier': peppol_identifier.lower(), 'connect_token': connect_token}
        return self.request_public_http('GET', '/api/peppol/2/can_connect', params=params)

    def create_connection(self, peppol_identifier, db_uuid, company, public_key, auth_token=None, **company_details):
        data = {
            'peppol_identifier': peppol_identifier,
            'dbuuid': db_uuid,
            'company_id': company.id,
            'public_key': public_key,
            'auth_token': auth_token,
            **company_details
        }
        return self.request_public_jsonrpc('/api/peppol/2/connect', data)
