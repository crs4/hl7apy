"""
Escape sequences that are valid in HL7 v2 must survive parse_message(...).to_er7() untouched (issue #159)
"""
import unittest

from hl7apy.base_datatypes import FT, ST
from hl7apy.parser import parse_message
from hl7apy.v2_7.base_datatypes import ST as ST27

EC = {'FIELD': '|', 'COMPONENT': '^', 'SUBCOMPONENT': '&', 'REPETITION': '~', 'ESCAPE': '\\'}


def _oru(datatype, value, version='2.5', msh_2='^~\\&'):
    return ('MSH|{0}|LAB|ACME|EHR|HOSP|20261201083000||ORU^R01^ORU_R01|C4|P|{1}\r'
            'PID|1||12345^^^HOSP^MR||Doe^John\r'
            'OBR|1|ORD123|FIL456|24331-1^Lipid panel^LN\r'
            'OBX|1|{2}|11526-1^Report^LN||{3}||||||F').format(msh_2, version, datatype, value)


class TestEscapeSequences(unittest.TestCase):

    def _assert_round_trip(self, message):
        self.assertEqual(parse_message(message).to_er7().rstrip('\r'), message)

    def test_round_trip_any_textual_datatype(self):
        for seq in ('\\X41\\', '\\X0D0A\\', '\\C2842\\', '\\M2442\\', '\\M244242\\', '\\Zabc\\', '\\T\\', '\\E\\'):
            for datatype in ('ST', 'FT', 'TX'):
                with self.subTest(seq=seq, datatype=datatype):
                    self._assert_round_trip(_oru(datatype, 'before' + seq + 'after'))

    def test_round_trip_formatting_commands(self):
        for cmd in ('br', 'sp', 'sp3', 'fi', 'nf', 'in+4', 'in-4', 'ti4', 'sk2', 'ce'):
            with self.subTest(cmd=cmd):
                self._assert_round_trip(_oru('FT', 'Line one\\.' + cmd + '\\Line two'))

    def test_round_trip_adjacent_sequences(self):
        self._assert_round_trip(_oru('FT', '\\.br\\\\.br\\\\H\\Result\\N\\\\X41\\'))

    def test_round_trip_truncation_v28(self):
        self._assert_round_trip(_oru('ST', 'abcde\\P\\', '2.8', '^~\\&#'))

    def test_value_set_from_python(self):
        self.assertEqual(FT('a|b\\.br\\c\\d').to_er7(EC), 'a\\F\\b\\.br\\c\\E\\d')

    def test_invalid_sequences_are_escaped(self):
        for value, expected in (
            ('a\\b', 'a\\E\\b'),
            ('\\X4\\', '\\E\\X4\\E\\'),  # odd number of hex digits
            ('\\XZZ\\', '\\E\\XZZ\\E\\'),
            ('\\C28\\', '\\E\\C28\\E\\'),
            ('C:\\data\\lab', 'C:\\E\\data\\E\\lab'),
            ('\\P\\', '\\E\\P\\E\\'),  # defined only from v2.7 on
        ):
            with self.subTest(value=value):
                self.assertEqual(ST(value).to_er7(EC), expected)
        self.assertEqual(FT('\\.xx\\').to_er7(EC), '\\E\\.xx\\E\\')

    def test_escape_char_belongs_to_one_sequence_only(self):
        # \F\ is a sequence, the text after it is not: its trailing escape char must be escaped
        self.assertEqual(ST('\\F\\F\\').to_er7(EC), '\\F\\F\\E\\')

    def test_v27_datatypes(self):
        self.assertEqual(ST27('\\X41\\\\L\\\\P\\').to_er7(EC), '\\X41\\\\L\\\\P\\')

    def test_custom_escape_char(self):
        ec = dict(EC, ESCAPE='/')
        self.assertEqual(ST('/X41/ a/b').to_er7(ec), '/X41/ a/E/b')


if __name__ == '__main__':
    unittest.main()
