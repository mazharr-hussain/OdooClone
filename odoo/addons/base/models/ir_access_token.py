# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models
from odoo.tools.misc import hash_sign, verify_hash_signed


class IrAccessToken(models.Model):
    _name = 'ir.access.token'
    _description = 'Access Token'

    res_model = fields.Char('Resource Model', required=True, index=True)
    res_id = fields.Integer('Resource ID', required=True, index=True)
    scope = fields.Char('Scope', required=True)
    expiration_datetime = fields.Datetime('Expiration Datetime')
    owner_id = fields.Many2one('res.users')
    # Tokens are not stored.
    # However, it is necessary to maintain existing tokens as valid.
    # TODO: Remove `legacy_token` column and `_verify_legacy` method
    # when there are no more legacy tokens.
    legacy_token = fields.Char('Legacy Token', groups=fields.NO_ACCESS)

    @api.autovacuum
    def _gc_access_token(self):
        self.search([('expiration_datetime', '<', fields.Datetime.now())]).unlink()

    @api.model
    def _grant(self, record, scope, expiration=False, owner=None):
        """ Generates a token to grant access to record for the given scope.

        :return: newly generated token (``False`` if record is not valid)
        :rtype: str
        """
        record.ensure_one()
        if not record.id:
            return False

        if owner:
            owner.ensure_one()

        vals = {
            'res_model': record._name,
            'res_id': record.id,
            'scope': scope,
            'expiration_datetime': expiration,
            'owner_id': owner and owner.id,
        }
        access_token = self.create(vals)

        # It is necessary to embedded the id in the payload.
        # Indeed, if there are two tokens that can grant access to the same
        # record, it must be possible to invalidate only one of the two.
        vals['access_token_id'] = access_token.id

        # We can remove the expiration since this information is handled in ``hash_sign``
        vals.pop('expiration_datetime')

        # Generate a token based on these values
        # This ensures that if the data in the database is altered, it does not
        # change the intended behaviour of the token.
        return hash_sign(self.env, scope, vals, expiration=expiration)

    @api.model
    def _add_legacy_token(self, record, scope, token, expiration=None):
        """ Add a raw token value to access a record for the given scope.

        :rtype: NoneType
        """
        record.ensure_one()
        assert record.id
        self.create({
            'res_model': record._name,
            'res_id': record.id,
            'scope': scope,
            'expiration_datetime': expiration,
            'legacy_token': token,
        })

    @api.model
    def _verify(self, token, scope, owner=None, sudo_record=True):
        """ Verify the token and get the referenced record.

        :param sudo_record: determines whether the returned record should be sudoed
        :rtype: BaseModel | NoneType
        """
        try:
            payload = verify_hash_signed(self.env, scope, token)  # Expiration it verified
        except ValueError:
            payload = None
        if payload is None:
            # Maybe a legacy token (no embedded information)
            return self._verify_legacy(token, scope)

        if payload['owner_id']:
            owner.ensure_one()
            assert payload['owner_id'] == owner.id

        record = self.env[payload['res_model']].browse(payload['res_id'])
        if not record.exists():
            return None

        # Verify that the token provides access to the record to which it refers
        res = self.search_count([
            ('id', '=', payload['access_token_id']),
            # To ensure the integrity of the database
            # If system user change information, this will invalidate the token
            ('res_model', '=', payload['res_model']),
            ('res_id', '=', payload['res_id']),
            ('scope', '=', payload['scope']),
            ('owner_id', '=', payload['owner_id']),
        ], limit=1)
        if not res:
            return None

        return record.sudo(sudo_record)

    @api.model
    def _verify_legacy(self, token, scope, sudo_record=True):
        """ Verify the token according raw value and get the referenced record.

        :param sudo_record: determines whether the returned record should be sudoed
        :rtype: BaseModel | NoneType
        """
        access_token = self.search([
            ('legacy_token', '=', token),
            ('scope', '=', scope),
            '|',
                ('expiration_datetime', '>=', fields.Datetime.now()),
                ('expiration_datetime', '=', False),
        ], limit=1)
        if not access_token:
            return None

        record = self.env[access_token.res_model].browse(access_token.res_id)
        if not record.exists():
            return None

        return record.sudo(sudo_record)

    @api.model
    def _revoke(self, record, scope, owner=None):
        """ Ensures that tokens for the record and scope are invalidated.

        :rtype: NoneType
        """
        record.ensure_one()
        if not record.id:
            return
        if owner:
            owner.ensure_one()

        access_tokens = self.search([
            ('res_model', '=', record._name),
            ('res_id', '=', record.id),
            ('scope', '=', scope),
            ('owner_id', '=', owner and owner.id),
        ])
        access_tokens.unlink()

    @api.model
    def _retrieve(self, record, scope, owner=None):
        """ Retrieve a token for the record and scope.

        :return: the access token if exists, ``False`` otherwise
        :rtype: str | bool
        """
        record.ensure_one()
        if not record.id:
            return False

        if owner:
            owner.ensure_one()

        access_token = self.search([
            ('res_model', '=', record._name),
            ('res_id', '=', record.id),
            ('scope', '=', scope),
            ('owner_id', '=', owner and owner.id),
            '|',
                ('expiration_datetime', '>=', fields.Datetime.now()),
                ('expiration_datetime', '=', False),
        ], limit=1)

        if not access_token:
            return False

        if access_token.legacy_token:
            return access_token.legacy_token

        # /!\ Order must match the order in ``_grant`` method
        vals = {
            'res_model': record._name,
            'res_id': record.id,
            'scope': scope,
            'owner_id': owner and owner.id,
            'access_token_id': access_token.id,
        }
        return hash_sign(self.env, scope, vals, expiration=access_token.expiration_datetime)
