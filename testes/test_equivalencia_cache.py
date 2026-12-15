import unittest
import numpy as np
from ferramentas import mrc_duas_levas as m

class EquivalenciaCache(unittest.TestCase):
    def test_equivalencia(self):
        rng=np.random.default_rng(123)
        draws=np.zeros((350,60),bool)
        for row in draws: row[rng.choice(60,6,replace=False)]=True
        ages=np.zeros_like(draws,dtype=np.int32)
        for i in range(1,len(draws)): ages[i]=np.where(draws[i-1],0,ages[i-1]+1)
        atraso=(ages>=10).sum(axis=1); bases={}; cache={}
        for third,peso in [(False,2),(False,3),(True,11),(True,42)]:
            a,b=m.pontuar(draws,ages,atraso,3,24,120,5,peso,third,{})
            x,y=m.pontuar(draws,ages,atraso,3,24,120,5,peso,third,bases,cache)
            np.testing.assert_array_equal(a,x); np.testing.assert_array_equal(b,y)
            ordem=np.argsort(-a[300:],axis=1,kind="stable")
            prefix=np.cumsum(np.take_along_axis(draws[300:],ordem,axis=1),axis=1,dtype=np.int16)
            for k in m.AXES[-1]:
                np.testing.assert_array_equal(prefix[:,k-1],np.take_along_axis(draws[300:],ordem[:,:k],axis=1).sum(axis=1))

if __name__=="__main__": unittest.main()
