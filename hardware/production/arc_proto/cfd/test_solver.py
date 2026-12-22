# SPDX-License-Identifier: MIT
"""Assumed synthetic inputs to conservation checks."""
import unittest
from solve import setup, mesh, variants, np, AIR, OUT, BAT, FOAM, SINK

class Conservation(unittest.TestCase):
    def test_domain_and_clearance(self):
        for case in variants:
            g=mesh(case,0)
            self.assertTrue(np.all(np.array([np.ptp(a) for a in g.e])>=5*np.array([206.4,234.45,85.7])))
            gap=min(g.pos[2,g.tag==SINK]-500*g.widths[2,g.tag==SINK])-max(g.pos[2,g.tag==BAT]+500*g.widths[2,g.tag==BAT])
            self.assertAlmostEqual(gap,5 if case=='sheet' else 3)
            self.assertEqual(FOAM in g.tag,case=='sheet')
    def test_isothermal_and_solar(self):
        g=mesh('sun',0)
        flow,matrix,sun,report=setup(g,'sun')
        t=np.zeros(len(g.tag))
        f,b=flow(t)
        self.assertAlmostEqual(sun.sum(),1000*(.166*.163*.35+(.192**2-.166*.163)*.25))
        self.assertTrue(np.all(f==0) and np.all(b==0))
        self.assertEqual(np.abs(matrix(t,f,b)@t).max(),0)
        t[g.tag==AIR]=5.
        t[g.tag> AIR]=15.
        f,b=flow(t)
        mass,total,_,_,_=report(t,f,b,sun)
        self.assertLess(mass,1e-10)
        self.assertAlmostEqual((matrix(t,f,b)@t).sum(),total,places=7)

if __name__=='__main__':unittest.main()
