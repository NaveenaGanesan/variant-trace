from collections import Counter
import unittest

from variant_trace.datasets.fifty import STRATA, select


class FiftySelectionTests(unittest.TestCase):
    def pairs(self):
        old, new = {}, {}
        i = 0
        text = 'This laboratory reports affected patients and clinical observations that should be inspected with the original case data and relevant family findings.'
        for group, quota in STRATA:
            for _ in range(quota):
                i += 1
                acc = f'TEST-{i}'
                def scv(classification, comment=None, accession='A'):
                    return {'accession': accession, 'classification': classification, 'comments': [comment] if comment else [],
                            'descriptions': [], 'pmids': [], 'origins': ['germline']}
                def row(classification, submissions):
                    return {'variation_id':str(i),'allele_id':str(i),'condition_id':'test-condition',
                            'genes':[f'TESTGENE{i}'],'locations':[{'Assembly':'test','start':str(i)}],
                            'classification':classification,'submissions':submissions,'variant_pmids':[]}
                if group=='reasoned_change':
                    a,b=row('Likely pathogenic',[scv('Likely pathogenic')]),row('Pathogenic',[scv('Pathogenic',text)])
                elif group=='concordant_narrative':
                    a,b=row('Pathogenic',[scv('Pathogenic')]),row('Pathogenic',[scv('Pathogenic'),scv('Pathogenic',text,'B')])
                elif group=='unexplained_change':
                    a,b=row('Uncertain significance',[scv('Uncertain significance')]),row('Likely benign',[scv('Likely benign')])
                elif group in ['stable_pathogenic','stable_other']:
                    label='Pathogenic' if group=='stable_pathogenic' else 'Uncertain significance'
                    a,b=row(label,[scv(label)]),row(label,[scv(label)])
                elif group=='same_direction_conflict':
                    a,b=row('Pathogenic',[scv('Pathogenic')]),row('Conflicting interpretations of pathogenicity',[scv('Pathogenic'),scv('Likely pathogenic',accession='B')])
                else:
                    a,b=row('Pathogenic',[scv('Pathogenic')]),row('not provided',[scv('not provided','This is a literature report and does not necessarily reflect the clinical interpretation.')])
                old[acc],new[acc]=a,b
        return old,new

    def test_fixed_quotas_order_and_caps(self):
        a,b=self.pairs()
        first,audit=select(a,b)
        second,_=select(dict(reversed(list(a.items()))),dict(reversed(list(b.items()))))
        self.assertEqual(first,second)
        self.assertEqual(Counter(r['stratum'] for r in first),dict(STRATA))
        self.assertEqual(len({r['variation_id'] for r in first}),50)
        self.assertTrue(all(n<=3 for n in audit['selected_genes'].values()))

    def test_prior_gene_is_excluded_without_relaxing_the_quota(self):
        a,b=self.pairs()
        a['TEST-1']['genes']=b['TEST-1']['genes']=['BRCA1']
        with self.assertRaisesRegex(ValueError,'cannot meet prespecified quota'):
            select(a,b)

    def test_condition_mismatch_cannot_enter_the_cohort(self):
        a,b=self.pairs()
        b['TEST-1']['condition_id']='different-condition'
        with self.assertRaisesRegex(ValueError,'cannot meet prespecified quota'):
            select(a,b)


if __name__=='__main__':unittest.main()
