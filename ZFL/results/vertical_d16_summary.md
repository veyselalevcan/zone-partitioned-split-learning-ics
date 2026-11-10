Seeds [42, 43, 44, 45, 46]. Detected attacks (K1 + invariants), mean ± sd. Tests: pooled McNemar (ref_only / new_only, p) and bootstrap 95 % CI of the difference.

### default

| subset (n) | B0 | B1 | B1-mean | B2 | M | M+inv | M-frozen | M-mean | M+inv-mean | M-frozen-mean |
|---|---|---|---|---|---|---|---|---|---|---|
| all (36) | 30.6 ± 0.5 | 32.0 ± 0.6 | 29.8 ± 1.0 | 33.0 ± 0.6 | 32.4 ± 0.8 | 32.6 ± 0.5 | 32.6 ± 0.8 | 28.2 ± 2.0 | 31.2 ± 1.2 | 31.2 ± 0.7 |
| cross_doc (11) | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 10.8 ± 0.4 | 11.0 ± 0.0 | 11.0 ± 0.0 |
| cross_either (17) | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 16.8 ± 0.4 | 17.0 ± 0.0 | 17.0 ± 0.0 |
| intra (19) | 13.6 ± 0.5 | 15.0 ± 0.6 | 12.8 ± 1.0 | 16.0 ± 0.6 | 15.4 ± 0.8 | 15.6 ± 0.5 | 15.6 ± 0.8 | 11.4 ± 1.7 | 14.2 ± 1.2 | 14.2 ± 0.7 |

| subset | comparison | difference [CI] | McNemar |
|---|---|---|---|
| all | M vs B0 | +1.8 [+0.0, +4.4] | 1/10, p=0.012 |
| all | M vs B1 | +0.4 [-1.8, +3.0] | 5/7, p=0.774 |
| all | M+inv vs B0 | +2.0 [+0.2, +4.6] | 0/10, p=0.002 |
| all | M+inv vs B1 | +0.6 [-1.6, +3.2] | 4/7, p=0.549 |
| all | M-frozen vs B0 | +2.0 [-1.2, +5.4] | 4/14, p=0.031 |
| all | M-frozen vs B1 | +0.6 [+0.0, +1.4] | 0/3, p=0.250 |
| all | M-mean vs B0 | -2.4 [-6.2, +1.2] | 19/7, p=0.029 |
| all | M-mean vs B1-mean | -1.6 [-4.6, +1.2] | 14/6, p=0.115 |
| all | M+inv-mean vs B0 | +0.6 [-1.2, +3.0] | 4/7, p=0.549 |
| all | M+inv-mean vs B1-mean | +1.4 [-1.4, +4.6] | 5/12, p=0.143 |
| all | M-frozen-mean vs B0 | +0.6 [-2.6, +3.8] | 7/10, p=0.629 |
| all | M-frozen-mean vs B1-mean | +1.4 [+0.0, +3.6] | 0/7, p=0.016 |
| cross_doc | M vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-frozen vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-mean vs B0 | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_doc | M-mean vs B1-mean | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_doc | M+inv-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-frozen-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M+inv vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M+inv vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-frozen vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-mean vs B0 | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_either | M-mean vs B1-mean | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_either | M+inv-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M+inv-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-frozen-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| intra | M vs B0 | +1.8 [+0.0, +4.2] | 1/10, p=0.012 |
| intra | M vs B1 | +0.4 [-1.8, +3.0] | 5/7, p=0.774 |
| intra | M+inv vs B0 | +2.0 [+0.2, +4.4] | 0/10, p=0.002 |
| intra | M+inv vs B1 | +0.6 [-1.6, +3.2] | 4/7, p=0.549 |
| intra | M-frozen vs B0 | +2.0 [-1.0, +5.4] | 4/14, p=0.031 |
| intra | M-frozen vs B1 | +0.6 [+0.0, +1.2] | 0/3, p=0.250 |
| intra | M-mean vs B0 | -2.2 [-5.8, +1.4] | 18/7, p=0.043 |
| intra | M-mean vs B1-mean | -1.4 [-4.2, +1.4] | 13/6, p=0.167 |
| intra | M+inv-mean vs B0 | +0.6 [-1.2, +3.0] | 4/7, p=0.549 |
| intra | M+inv-mean vs B1-mean | +1.4 [-1.4, +4.4] | 5/12, p=0.143 |
| intra | M-frozen-mean vs B0 | +0.6 [-2.6, +3.8] | 7/10, p=0.629 |
| intra | M-frozen-mean vs B1-mean | +1.4 [+0.0, +3.6] | 0/7, p=0.016 |

### at_0.5

| subset (n) | B0 | B1 | B1-mean | B2 | M | M+inv | M-frozen | M-mean | M+inv-mean | M-frozen-mean |
|---|---|---|---|---|---|---|---|---|---|---|
| all (36) | 28.8 ± 0.4 | 15.4 ± 7.7 | 20.6 ± 1.6 | 21.2 ± 10.6 | 21.8 ± 1.7 | 28.0 ± 0.6 | 15.4 ± 7.7 | 19.6 ± 2.2 | 28.2 ± 1.0 | 20.6 ± 1.6 |
| cross_doc (11) | 11.0 ± 0.0 | 7.6 ± 3.8 | 9.8 ± 0.4 | 8.4 ± 4.2 | 10.2 ± 0.4 | 11.0 ± 0.0 | 7.6 ± 3.8 | 9.2 ± 0.4 | 11.0 ± 0.0 | 9.8 ± 0.4 |
| cross_either (17) | 17.0 ± 0.0 | 11.6 ± 5.8 | 14.8 ± 0.4 | 12.4 ± 6.2 | 16.0 ± 0.6 | 16.8 ± 0.4 | 11.6 ± 5.8 | 15.0 ± 0.6 | 16.8 ± 0.4 | 14.8 ± 0.4 |
| intra (19) | 11.8 ± 0.4 | 3.8 ± 1.9 | 5.8 ± 1.3 | 8.8 ± 4.4 | 5.8 ± 1.2 | 11.2 ± 0.4 | 3.8 ± 1.9 | 4.6 ± 1.7 | 11.4 ± 0.8 | 5.8 ± 1.3 |

| subset | comparison | difference [CI] | McNemar |
|---|---|---|---|
| all | M vs B0 | -7.0 [-11.4, -3.0] | 35/0, p=0.000 |
| all | M vs B1 | +6.4 [+4.6, +8.4] | 0/32, p=0.000 |
| all | M+inv vs B0 | -0.8 [-2.2, +0.0] | 4/0, p=0.125 |
| all | M+inv vs B1 | +12.6 [+8.6, +17.0] | 0/63, p=0.000 |
| all | M-frozen vs B0 | -13.4 [-18.0, -9.2] | 67/0, p=0.000 |
| all | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| all | M-mean vs B0 | -9.2 [-14.2, -4.6] | 47/1, p=0.000 |
| all | M-mean vs B1-mean | -1.0 [-4.4, +2.0] | 16/11, p=0.442 |
| all | M+inv-mean vs B0 | -0.6 [-2.0, +0.4] | 4/1, p=0.375 |
| all | M+inv-mean vs B1-mean | +7.6 [+3.4, +12.4] | 3/41, p=0.000 |
| all | M-frozen-mean vs B0 | -8.2 [-13.2, -3.8] | 42/1, p=0.000 |
| all | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M vs B0 | -0.8 [-2.4, +0.0] | 4/0, p=0.125 |
| cross_doc | M vs B1 | +2.6 [+2.2, +3.4] | 0/13, p=0.000 |
| cross_doc | M+inv vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv vs B1 | +3.4 [+2.2, +5.4] | 0/17, p=0.000 |
| cross_doc | M-frozen vs B0 | -3.4 [-5.4, -2.2] | 17/0, p=0.000 |
| cross_doc | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-mean vs B0 | -1.8 [-4.4, +0.0] | 9/0, p=0.004 |
| cross_doc | M-mean vs B1-mean | -0.6 [-2.8, +0.8] | 5/2, p=0.453 |
| cross_doc | M+inv-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv-mean vs B1-mean | +1.2 [+0.0, +3.2] | 0/6, p=0.031 |
| cross_doc | M-frozen-mean vs B0 | -1.2 [-3.2, +0.0] | 6/0, p=0.031 |
| cross_doc | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M vs B0 | -1.0 [-2.8, +0.0] | 5/0, p=0.062 |
| cross_either | M vs B1 | +4.4 [+3.4, +6.0] | 0/22, p=0.000 |
| cross_either | M+inv vs B0 | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_either | M+inv vs B1 | +5.2 [+3.4, +7.4] | 0/26, p=0.000 |
| cross_either | M-frozen vs B0 | -5.4 [-7.8, -3.4] | 27/0, p=0.000 |
| cross_either | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-mean vs B0 | -2.0 [-4.6, +0.0] | 10/0, p=0.002 |
| cross_either | M-mean vs B1-mean | +0.2 [-2.6, +2.6] | 5/6, p=1.000 |
| cross_either | M+inv-mean vs B0 | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_either | M+inv-mean vs B1-mean | +2.0 [+0.0, +4.8] | 0/10, p=0.002 |
| cross_either | M-frozen-mean vs B0 | -2.2 [-5.2, +0.0] | 11/0, p=0.001 |
| cross_either | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| intra | M vs B0 | -6.0 [-9.6, -2.6] | 30/0, p=0.000 |
| intra | M vs B1 | +2.0 [+0.8, +3.2] | 0/10, p=0.002 |
| intra | M+inv vs B0 | -0.6 [-1.8, +0.0] | 3/0, p=0.250 |
| intra | M+inv vs B1 | +7.4 [+4.0, +11.2] | 0/37, p=0.000 |
| intra | M-frozen vs B0 | -8.0 [-11.6, -4.4] | 40/0, p=0.000 |
| intra | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| intra | M-mean vs B0 | -7.2 [-11.2, -3.4] | 37/1, p=0.000 |
| intra | M-mean vs B1-mean | -1.2 [-3.2, +0.4] | 11/5, p=0.210 |
| intra | M+inv-mean vs B0 | -0.4 [-1.8, +0.6] | 3/1, p=0.625 |
| intra | M+inv-mean vs B1-mean | +5.6 [+2.0, +9.6] | 3/31, p=0.000 |
| intra | M-frozen-mean vs B0 | -6.0 [-9.8, -2.4] | 31/1, p=0.000 |
| intra | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |

### at_1.0

| subset (n) | B0 | B1 | B1-mean | B2 | M | M+inv | M-frozen | M-mean | M+inv-mean | M-frozen-mean |
|---|---|---|---|---|---|---|---|---|---|---|
| all (36) | 29.2 ± 0.7 | 20.2 ± 1.0 | 22.4 ± 0.8 | 26.6 ± 0.5 | 24.6 ± 1.9 | 29.0 ± 0.6 | 20.2 ± 1.0 | 22.8 ± 1.7 | 29.4 ± 0.5 | 22.8 ± 0.7 |
| cross_doc (11) | 11.0 ± 0.0 | 9.4 ± 0.5 | 10.2 ± 0.4 | 10.4 ± 0.5 | 10.4 ± 0.5 | 11.0 ± 0.0 | 9.4 ± 0.5 | 9.6 ± 0.8 | 11.0 ± 0.0 | 10.2 ± 0.4 |
| cross_either (17) | 17.0 ± 0.0 | 14.4 ± 0.5 | 15.2 ± 0.4 | 15.4 ± 0.5 | 16.2 ± 0.7 | 16.8 ± 0.4 | 14.4 ± 0.5 | 15.6 ± 0.8 | 17.0 ± 0.0 | 15.6 ± 0.5 |
| intra (19) | 12.2 ± 0.7 | 5.8 ± 1.2 | 7.2 ± 1.0 | 11.2 ± 0.4 | 8.4 ± 1.4 | 12.2 ± 0.4 | 5.8 ± 1.2 | 7.2 ± 1.0 | 12.4 ± 0.5 | 7.2 ± 1.0 |

| subset | comparison | difference [CI] | McNemar |
|---|---|---|---|
| all | M vs B0 | -4.6 [-8.4, -1.4] | 25/2, p=0.000 |
| all | M vs B1 | +4.4 [+1.8, +7.4] | 1/23, p=0.000 |
| all | M+inv vs B0 | -0.2 [-1.4, +1.0] | 3/2, p=1.000 |
| all | M+inv vs B1 | +8.8 [+4.4, +13.6] | 1/45, p=0.000 |
| all | M-frozen vs B0 | -9.0 [-14.0, -4.4] | 46/1, p=0.000 |
| all | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| all | M-mean vs B0 | -6.4 [-11.0, -2.2] | 35/3, p=0.000 |
| all | M-mean vs B1-mean | +0.4 [-3.0, +4.0] | 11/13, p=0.839 |
| all | M+inv-mean vs B0 | +0.2 [-1.0, +1.4] | 2/3, p=1.000 |
| all | M+inv-mean vs B1-mean | +7.0 [+2.8, +11.8] | 1/36, p=0.000 |
| all | M-frozen-mean vs B0 | -6.4 [-10.8, -2.4] | 34/2, p=0.000 |
| all | M-frozen-mean vs B1-mean | +0.4 [+0.0, +1.2] | 0/2, p=0.500 |
| cross_doc | M vs B0 | -0.6 [-1.8, +0.0] | 3/0, p=0.250 |
| cross_doc | M vs B1 | +1.0 [+0.0, +2.4] | 0/5, p=0.062 |
| cross_doc | M+inv vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv vs B1 | +1.6 [+0.0, +4.0] | 0/8, p=0.008 |
| cross_doc | M-frozen vs B0 | -1.6 [-4.0, +0.0] | 8/0, p=0.008 |
| cross_doc | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-mean vs B0 | -1.4 [-3.4, +0.0] | 7/0, p=0.016 |
| cross_doc | M-mean vs B1-mean | -0.6 [-1.8, +0.0] | 4/1, p=0.375 |
| cross_doc | M+inv-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv-mean vs B1-mean | +0.8 [+0.0, +2.4] | 0/4, p=0.125 |
| cross_doc | M-frozen-mean vs B0 | -0.8 [-2.4, +0.0] | 4/0, p=0.125 |
| cross_doc | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M vs B0 | -0.8 [-2.2, +0.0] | 4/0, p=0.125 |
| cross_either | M vs B1 | +1.8 [+0.0, +4.0] | 0/9, p=0.004 |
| cross_either | M+inv vs B0 | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_either | M+inv vs B1 | +2.4 [+0.0, +5.2] | 0/12, p=0.000 |
| cross_either | M-frozen vs B0 | -2.6 [-5.6, +0.0] | 13/0, p=0.000 |
| cross_either | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-mean vs B0 | -1.4 [-3.4, +0.0] | 7/0, p=0.016 |
| cross_either | M-mean vs B1-mean | +0.4 [-1.8, +3.0] | 4/6, p=0.754 |
| cross_either | M+inv-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M+inv-mean vs B1-mean | +1.8 [+0.0, +4.6] | 0/9, p=0.004 |
| cross_either | M-frozen-mean vs B0 | -1.4 [-3.6, +0.0] | 7/0, p=0.016 |
| cross_either | M-frozen-mean vs B1-mean | +0.4 [+0.0, +1.2] | 0/2, p=0.500 |
| intra | M vs B0 | -3.8 [-7.2, -0.8] | 21/2, p=0.000 |
| intra | M vs B1 | +2.6 [+0.8, +4.8] | 1/14, p=0.001 |
| intra | M+inv vs B0 | +0.0 [-1.2, +1.2] | 2/2, p=1.000 |
| intra | M+inv vs B1 | +6.4 [+2.8, +10.0] | 1/33, p=0.000 |
| intra | M-frozen vs B0 | -6.4 [-10.2, -2.8] | 33/1, p=0.000 |
| intra | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| intra | M-mean vs B0 | -5.0 [-9.0, -1.4] | 28/3, p=0.000 |
| intra | M-mean vs B1-mean | +0.0 [-2.6, +2.6] | 7/7, p=1.000 |
| intra | M+inv-mean vs B0 | +0.2 [-1.0, +1.4] | 2/3, p=1.000 |
| intra | M+inv-mean vs B1-mean | +5.2 [+1.8, +9.0] | 1/27, p=0.000 |
| intra | M-frozen-mean vs B0 | -5.0 [-8.8, -1.4] | 27/2, p=0.000 |
| intra | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |

### at_2.0

| subset (n) | B0 | B1 | B1-mean | B2 | M | M+inv | M-frozen | M-mean | M+inv-mean | M-frozen-mean |
|---|---|---|---|---|---|---|---|---|---|---|
| all (36) | 30.4 ± 0.5 | 30.8 ± 1.0 | 25.2 ± 2.5 | 32.0 ± 0.6 | 28.8 ± 0.7 | 30.8 ± 0.4 | 31.4 ± 0.8 | 25.8 ± 1.5 | 30.0 ± 0.0 | 26.6 ± 2.8 |
| cross_doc (11) | 11.0 ± 0.0 | 11.0 ± 0.0 | 10.4 ± 0.5 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 10.8 ± 0.4 | 11.0 ± 0.0 | 10.6 ± 0.5 |
| cross_either (17) | 17.0 ± 0.0 | 17.0 ± 0.0 | 15.8 ± 0.7 | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 16.8 ± 0.4 | 17.0 ± 0.0 | 16.4 ± 0.5 |
| intra (19) | 13.4 ± 0.5 | 13.8 ± 1.0 | 9.4 ± 1.9 | 15.0 ± 0.6 | 11.8 ± 0.7 | 13.8 ± 0.4 | 14.4 ± 0.8 | 9.0 ± 1.1 | 13.0 ± 0.0 | 10.2 ± 2.5 |

| subset | comparison | difference [CI] | McNemar |
|---|---|---|---|
| all | M vs B0 | -1.6 [-5.4, +2.0] | 15/7, p=0.134 |
| all | M vs B1 | -2.0 [-4.4, -0.2] | 11/1, p=0.006 |
| all | M+inv vs B0 | +0.4 [-2.6, +3.4] | 5/7, p=0.774 |
| all | M+inv vs B1 | +0.0 [-2.6, +2.8] | 6/6, p=1.000 |
| all | M-frozen vs B0 | +1.0 [-2.4, +4.6] | 7/12, p=0.359 |
| all | M-frozen vs B1 | +0.6 [-0.6, +2.4] | 1/4, p=0.375 |
| all | M-mean vs B0 | -4.6 [-9.0, -0.2] | 28/5, p=0.000 |
| all | M-mean vs B1-mean | +0.6 [-2.2, +3.8] | 10/13, p=0.678 |
| all | M+inv-mean vs B0 | -0.4 [-3.2, +2.6] | 7/5, p=0.774 |
| all | M+inv-mean vs B1-mean | +4.8 [+1.0, +9.0] | 4/28, p=0.000 |
| all | M-frozen-mean vs B0 | -3.8 [-7.6, -0.4] | 24/5, p=0.001 |
| all | M-frozen-mean vs B1-mean | +1.4 [+0.2, +2.8] | 0/7, p=0.016 |
| cross_doc | M vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-frozen vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-mean vs B0 | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_doc | M-mean vs B1-mean | +0.4 [-0.6, +1.8] | 1/3, p=0.625 |
| cross_doc | M+inv-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv-mean vs B1-mean | +0.6 [+0.0, +1.8] | 0/3, p=0.250 |
| cross_doc | M-frozen-mean vs B0 | -0.4 [-1.2, +0.0] | 2/0, p=0.500 |
| cross_doc | M-frozen-mean vs B1-mean | +0.2 [+0.0, +0.6] | 0/1, p=1.000 |
| cross_either | M vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M+inv vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M+inv vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-frozen vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-mean vs B0 | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_either | M-mean vs B1-mean | +1.0 [-0.4, +2.8] | 1/6, p=0.125 |
| cross_either | M+inv-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M+inv-mean vs B1-mean | +1.2 [+0.0, +3.0] | 0/6, p=0.031 |
| cross_either | M-frozen-mean vs B0 | -0.6 [-1.6, +0.0] | 3/0, p=0.250 |
| cross_either | M-frozen-mean vs B1-mean | +0.6 [+0.0, +1.6] | 0/3, p=0.250 |
| intra | M vs B0 | -1.6 [-5.4, +2.0] | 15/7, p=0.134 |
| intra | M vs B1 | -2.0 [-4.2, -0.2] | 11/1, p=0.006 |
| intra | M+inv vs B0 | +0.4 [-2.6, +3.2] | 5/7, p=0.774 |
| intra | M+inv vs B1 | +0.0 [-2.6, +2.8] | 6/6, p=1.000 |
| intra | M-frozen vs B0 | +1.0 [-2.4, +4.4] | 7/12, p=0.359 |
| intra | M-frozen vs B1 | +0.6 [-0.6, +2.4] | 1/4, p=0.375 |
| intra | M-mean vs B0 | -4.4 [-8.6, -0.2] | 27/5, p=0.000 |
| intra | M-mean vs B1-mean | -0.4 [-2.6, +2.4] | 9/7, p=0.804 |
| intra | M+inv-mean vs B0 | -0.4 [-3.4, +2.6] | 7/5, p=0.774 |
| intra | M+inv-mean vs B1-mean | +3.6 [+0.0, +7.4] | 4/22, p=0.001 |
| intra | M-frozen-mean vs B0 | -3.2 [-6.8, -0.0] | 21/5, p=0.002 |
| intra | M-frozen-mean vs B1-mean | +0.8 [+0.0, +2.0] | 0/4, p=0.125 |

### Operating statistics (default threshold)

| variant | FA/h | window FPR | median MTTD s | zone acc. | asset acc. |
|---|---|---|---|---|---|
| B0 | 2.14 ± 0.52 | 0.0309 ± 0.0094 | 31 ± 7 | 0.82 ± 0.04 | 0.76 ± 0.05 |
| B1 | 3.07 ± 0.34 | 0.4623 ± 0.0447 | 24 ± 0 | 0.64 ± 0.01 | 0.64 ± 0.01 |
| B1-mean | 2.82 ± 0.44 | 0.2018 ± 0.0301 | 30 ± 5 | 0.70 ± 0.01 | 0.69 ± 0.02 |
| B2 | 3.09 ± 0.34 | 0.4625 ± 0.0447 | 24 ± 0 | 0.64 ± 0.01 | 0.64 ± 0.01 |
| M | 5.21 ± 0.73 | 0.2564 ± 0.0755 | 28 ± 7 | 0.76 ± 0.06 | 0.71 ± 0.06 |
| M+inv | 5.22 ± 0.73 | 0.2565 ± 0.0755 | 24 ± 0 | 0.76 ± 0.06 | 0.71 ± 0.06 |
| M-frozen | 3.79 ± 0.44 | 0.4829 ± 0.0444 | 24 ± 0 | 0.58 ± 0.01 | 0.57 ± 0.02 |
| M-mean | 2.98 ± 0.20 | 0.1010 ± 0.0317 | 39 ± 7 | 0.76 ± 0.03 | 0.73 ± 0.02 |
| M+inv-mean | 3.00 ± 0.20 | 0.1012 ± 0.0317 | 24 ± 0 | 0.76 ± 0.03 | 0.73 ± 0.02 |
| M-frozen-mean | 2.98 ± 0.42 | 0.2029 ± 0.0301 | 35 ± 9 | 0.65 ± 0.02 | 0.64 ± 0.01 |

### Zone localisation, paired

| comparison | pairs | mean difference [CI] |
|---|---|---|
| M vs B0 | 127 | -0.04 [-0.12, +0.03] |
| M vs B1 | 155 | +0.10 [+0.02, +0.17] |
| M+inv vs B0 | 127 | -0.04 [-0.12, +0.03] |
| M+inv vs B1 | 155 | +0.10 [+0.02, +0.17] |
| M-frozen vs B0 | 127 | -0.22 [-0.31, -0.13] |
| M-frozen vs B1 | 160 | -0.06 [-0.10, -0.02] |
| M-mean vs B0 | 118 | -0.08 [-0.16, -0.01] |
| M-mean vs B1-mean | 135 | +0.10 [+0.02, +0.16] |
| M+inv-mean vs B0 | 118 | -0.08 [-0.16, -0.01] |
| M+inv-mean vs B1-mean | 135 | +0.10 [+0.02, +0.16] |
| M-frozen-mean vs B0 | 125 | -0.19 [-0.28, -0.10] |
| M-frozen-mean vs B1-mean | 149 | -0.02 [-0.05, +0.00] |

### Reframed H1 (DESIGN 5.5)

- M: M−B1 at 1 FA/h +4.4 (p=0.000) → True; M−B0 -4.6 → False; localisation vs B1 CI low 0.01935483870967742 → True; **H1 not met**
- M-mean: M−B1 at 1 FA/h +0.4 (p=0.839) → False; M−B0 -6.4 → False; localisation vs B1 CI low 0.022222222222222223 → True; **H1 not met**
