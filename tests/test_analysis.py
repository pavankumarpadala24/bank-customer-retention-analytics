import unittest
import json
import numpy as np
import pandas as pd
from scipy.special import expit
import analysis as a


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=a.simulate()
        cls.sql={p.stem:p.read_text(encoding='utf8') for p in (a.ROOT/'sql').glob('0*.sql')}
        cls.d,cls.tables=a.query_tables(cls.raw,cls.sql)
        cls.report=a.analyze(cls.d,cls.tables)
        cls.model=a.risk_model(cls.d,cls.tables)

    def test_source(self):
        self.assertEqual(a.validate(self.raw)['transactions'],63823)
        for k,v in self.raw.items():
            pd.testing.assert_frame_equal(v,pd.read_csv(a.ROOT/'data'/(k+'.csv')))

    def test_duplicate_assignment(self):
        data={k:v.copy() for k,v in self.raw.items()}
        data['assignments'].loc[0,'customer_id']=2
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            a.validate(data)

    def test_invalid_input(self):
        data={k:v.copy() for k,v in self.raw.items()}
        data['transactions'].loc[0,'day_num']=61
        with self.assertRaisesRegex(ValueError,'Invalid'):
            a.validate(data)
        data['customers'].loc[0,'signup_month']=None
        with self.assertRaisesRegex(ValueError,'Missing'):
            a.validate(data)

    def test_denominator(self):
        self.assertEqual(self.d.retained.sum(),7355)
        self.assertEqual((self.d.next_tx==0).sum(),4645)
        self.assertTrue((self.d.retained==(self.d.next_tx>0)).all())
        self.assertEqual(self.tables['02_cohorts'].change_pp.isna().sum(),2)
        self.assertEqual(self.tables['02_cohorts'].customers.sum(),12000)

    def test_future_activity_cannot_change_features(self):
        changed=self.raw.copy()
        changed['transactions']=changed['transactions'].query('day_num<=30')
        d,_=a.query_tables(changed,self.sql)
        pd.testing.assert_frame_equal(d[a.FEATURES],self.d[a.FEATURES])
        self.assertEqual(d.retained.sum(),0)

    def test_effects(self):
        self.assertEqual(a.plan(),4129)
        e=self.report['retention']
        self.assertAlmostEqual(e['diff'],277/6000)
        self.assertTrue(e['lo']<.03<e['hi'])
        self.assertLess(e['p'],1e-6)
        self.assertGreater(self.report['optout']['hi'],.01)
        self.assertAlmostEqual(self.report['economics']['net'],4.85)
        self.assertFalse(self.tables['economics'].passes.any())
        self.assertTrue(a.economics(e,{'hi':.009},cost=5)['passes'])
        self.assertFalse(a.economics(e,{'hi':.01},cost=5)['passes'])

    def test_segments(self):
        sums=self.tables['03_segments'].groupby('arm')[['n','retained','opt_out']].sum()
        pd.testing.assert_frame_equal(sums,self.tables['04_experiment'].set_index('arm')[sums.columns])
        self.assertGreater(self.report['interaction']['p'],.05)

    def test_scores(self):
        scores=self.tables['march_scores']
        self.assertEqual(len(scores),2031)
        controls=self.d.query("arm=='control' and signup_month=='2026-03'")
        self.assertEqual(set(scores.customer_id),set(controls.customer_id))
        p=expit(self.model['base_logit']+scores.filter(regex='^shap_').sum(axis=1))
        np.testing.assert_allclose(scores.risk,p)
        self.assertAlmostEqual(self.model['auc'],.53128,places=4)
        self.assertEqual(self.tables['calibration'].n.sum(),len(scores))

    def test_included_results(self):
        saved=json.loads((a.ROOT/'results/study.json').read_text(encoding='utf8'))
        self.assertAlmostEqual(saved['retention']['diff'],self.report['retention']['diff'])
        self.assertAlmostEqual(saved['model']['auc'],self.model['auc'],places=4)

if __name__=='__main__':
    unittest.main()
