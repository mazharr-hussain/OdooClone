import logging

from odoo import http
from odoo.exceptions import UserError
from odoo.http import request

_logger = logging.getLogger(__name__)


class PeppolAuthentication(http.Controller):

    @http.route('/peppol/authentication/callback/itsme', type='http', methods=['GET'], auth='user')
    def peppol_authentication_callback_itsme(self, connect_token, auth_token=None):
        """ Route called by the Proxy Server after itsme authentication."""
        def redirect(success=True, partner=None, error_message=None):
            if partner:
                # Notify the root/initial window of the authentication result. See JS service "peppol_auth_service".
                partner._bus_send("peppol_auth_channel", {'auth_result': 'success' if success else 'failure', 'error_message': error_message})
                # Action to close the window opened for authentication
            return request.redirect_query('/odoo/peppol-auth-callback-action', query={'success': success})

        request_data = request.env['account_edi_proxy_client.user']._decode_connect_token(connect_token)
        # we are sure company, peppol_identifier, and partner are set if the request_data is not None
        if not request_data:
            _logger.warning("Invalid request token connect_token=%s auth_token=%s", connect_token, auth_token)
            return redirect(success=False)

        partner = request_data.get('partner')
        if not auth_token:
            _logger.warning("Invalid auth token connect_token=%s auth_token=%s", connect_token, auth_token)
            return redirect(success=False, partner=partner)

        peppol_identifier = request_data.get('peppol_identifier')
        db_uuid = request.env['ir.config_parameter'].get_param('database.uuid')
        company = request_data.get('company')
        if not company or not peppol_identifier:
            return redirect(success=False, partner=partner)

        edi_mode = company._get_peppol_edi_mode()
        try:
            request.env['peppol.registration'].sudo()._create_connection(edi_mode, peppol_identifier, db_uuid, company, auth_token=auth_token)
        except UserError as e:
            _logger.warning("Could not create proxy user connect_token=%s auth_token=%s", connect_token, auth_token)
            return redirect(success=False, partner=partner, error_message=str(e))

        return redirect(success=True, partner=partner)
