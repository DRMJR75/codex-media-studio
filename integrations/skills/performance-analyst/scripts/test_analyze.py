import unittest
from analyze import summarize


class Review(unittest.TestCase):
    def setUp(self):
        self.a = dict(handle='example_studio', shortcode='a', published='2026-12-01T00:00:00+0000',
                      observed='2026-12-08T00:00:00Z',
                      metrics=dict(media_product_type='REELS', reach=0, saves=2, likes=-1))
        self.b = dict(self.a, shortcode='b', observed='2026-12-09T00:00:00Z')

    def test_age(self):
        self.assertEqual(summarize([self.a,self.b],7)['included'],1)
        self.assertEqual(summarize([self.b],7)['included'],0)

    def test_missing(self):
        s = summarize([self.a])
        self.assertIsNone(s['per_1000_reached']['saves']['rate'])
        self.assertIsNone(s['metrics']['likes']['median'])

    def test_mixed_data(self):
        for bad in (self.a,dict(self.b,handle='another_studio'),
                    dict(self.b,metrics={'media_product_type':'STORY'}),
                    dict(self.b,observed='2026-11-30T00:00:00Z')):
            self.assertRaises(ValueError,summarize,[self.a,bad])

    def test_rate(self):
        b = dict(self.b,metrics=dict(media_product_type='REELS',reach=200,saves=1))
        self.assertEqual(summarize([self.a,b])['per_1000_reached']['saves']['rate'],5)


if __name__ == '__main__':
    unittest.main()
