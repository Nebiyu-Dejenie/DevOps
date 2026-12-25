import unittest
from fees import fee


class Fees(unittest.TestCase):
    def test_normal(self): self.assertEqual(str(fee(1000)), "10.00")
    def test_minimum_and_maximum(self): self.assertEqual([str(fee(1)), str(fee(50000))], ["5.00", "100.00"])
    def test_not_positive(self):
        with self.assertRaises(ValueError): fee(0)
