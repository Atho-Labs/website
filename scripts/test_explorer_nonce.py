"""Explorer serialization preserves nonce digits before JavaScript parses JSON."""
import json
import unittest
from server.explorer_gateway import json_safe


class ExplorerNonceTests(unittest.TestCase):
    def test_nonce_values_are_decimal_strings_recursively(self):
        for nonce in (0, 208198, 9007199254740991, 9007199254740992, 18446744073709551615):
            value = json.loads(json.dumps(json_safe({'blocks': [{'header': {'nonce': nonce}}]})))
            self.assertEqual(value['blocks'][0]['header']['nonce'], str(nonce))

    def test_other_integer_and_unknown_fields_keep_existing_behavior(self):
        self.assertEqual(json_safe({'height': 0, 'nonce': None}), {'height': 0, 'nonce': None})
        self.assertEqual(json_safe({'nonce': '18446744073709551615'}), {'nonce': '18446744073709551615'})
        self.assertEqual(json_safe({'value_atoms': 18446744073709551615}), {'value_atoms': '18446744073709551615'})


if __name__ == '__main__':
    unittest.main()
