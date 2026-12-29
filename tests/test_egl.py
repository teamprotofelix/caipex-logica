import csv,json,unittest
from pathlib import Path
from tools.egl import parse,check,load,active,truth

base="""EGL 0.1 가상
사실 A 신청
사실 B 예외
규칙 R 사건 담당자 | A | B | 의무 기록 | S1
"""
class TestEGL(unittest.TestCase):
    def test_ir(self):
        self.assertEqual(load('examples/notice.egl'),json.loads(Path('examples/notice.ir.json').read_text()))
    def test_examples(self):
        for p in Path('examples').glob('*.egl'):
            self.assertEqual(check(load(p))['unreachable'],[])
    def test_three_values(self):
        r=parse(base)['rules'][0]
        self.assertIsNone(active(r,{'A':True}))
        self.assertIs(active(r,{'B':True}),False)
        self.assertIs(active(r,{'A':True,'B':False}),True)
        self.assertIsNone(truth({'NOT':['X']},{}))
    def test_invalid(self):
        for bad in ['NOT(A,B)','ALL(A)','ANY(A,)','X','A B','A()','ALL(A,B']:
            with self.assertRaises(ValueError):
                parse(base.replace('| A |','| '+bad+' |'))
        with self.assertRaises(ValueError):
            parse(base+base.splitlines()[-1])
    def test_conflict(self):
        m=parse(base+'규칙 X 사건 담당자 | ALL(A,NOT(B)) | - | 금지 기록 | S2')
        self.assertIn('LOG-001 사건/담당자/기록',check(m)['firstWitness'])
        self.assertIn('COM-001 candidate',check(m,target='사건/담당자/기록')['firstWitness'])
    def test_domain(self):
        self.assertEqual(check(parse(base+'제약 ALL(A,NOT(A))'))['status'],'UNKNOWN')
        self.assertEqual(check(parse(base+'제약 B'))['unreachable'],['R'])
        with self.assertRaises(ValueError):
            check(parse(base),parse(base+'제약 B'))
    def test_mutation(self):
        m=load('examples/notice.egl')
        out=check(m,load('examples/notice-mutant.egl'))
        self.assertEqual(out['cases'],512)
        self.assertEqual(set(out['firstWitness']),{'effect','basisOnly'})
        self.assertEqual(check(m,m)['firstWitness'],{})
    def test_pages(self):
        with open('docs/batches.csv') as f:
            self.assertEqual([i for r in csv.DictReader(f) for i in range(int(r['pdf_start']),int(r['pdf_end'])+1)],list(range(1,855)))
