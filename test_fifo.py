import unittest
from fifo import fifo_page_replacement, parse_reference_string

class TestFIFO(unittest.TestCase):
    def test_project_example(self):
        r = fifo_page_replacement('7, 0, 1, 2, 0, 3, 0, 4', 3)
        self.assertEqual((r['faults'], r['hits']), (7, 1))
        self.assertEqual(r['final_frames'], [4, 3, 0])
        self.assertEqual(r['final_queue'], [3, 0, 4])
        self.assertEqual(r['fault_rate'], 87.5)
    def test_hits_do_not_reorder(self):
        r = fifo_page_replacement([1, 2, 1, 3], 2)
        self.assertEqual(r['final_queue'], [2, 3])
    def test_one_frame(self):
        r = fifo_page_replacement([1, 1, 2], 1)
        self.assertEqual((r['faults'], r['hits']), (2, 1))
    def test_validation(self):
        for pages, count in [('', 3), ('1, x', 3), ('-1, 2', 3), ('1, 2', 0)]:
            with self.assertRaises(ValueError):
                fifo_page_replacement(pages, count)
    def test_spaces(self):
        self.assertEqual(parse_reference_string('1 2, 3'), [1, 2, 3])

if __name__ == '__main__':
    unittest.main()
