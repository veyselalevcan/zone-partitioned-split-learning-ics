Seeds [42, 43, 44, 45, 46]. Detected attacks (K1 + invariants), mean ± sd. Tests: pooled McNemar (ref_only / new_only, p) and bootstrap 95 % CI of the difference.

### default

| subset (n) | B0 | B1 | B1-mean | B2 | M | M+inv | M-frozen | M-mean | M+inv-mean | M-frozen-mean |
|---|---|---|---|---|---|---|---|---|---|---|
| all (36) | 30.6 ± 0.5 | 31.8 ± 0.4 | 29.4 ± 0.5 | 32.8 ± 0.4 | 32.2 ± 0.7 | 32.8 ± 0.7 | 32.4 ± 0.5 | 28.2 ± 1.0 | 31.0 ± 0.6 | 30.8 ± 0.4 |
| cross_doc (11) | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 |
| cross_either (17) | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 | 17.0 ± 0.0 |
| intra (19) | 13.6 ± 0.5 | 14.8 ± 0.4 | 12.4 ± 0.5 | 15.8 ± 0.4 | 15.2 ± 0.7 | 15.8 ± 0.7 | 15.4 ± 0.5 | 11.2 ± 1.0 | 14.0 ± 0.6 | 13.8 ± 0.4 |

| subset | comparison | difference [CI] | McNemar |
|---|---|---|---|
| all | M vs B0 | +1.6 [-0.8, +4.4] | 3/11, p=0.057 |
| all | M vs B1 | +0.4 [-1.8, +2.2] | 4/6, p=0.754 |
| all | M+inv vs B0 | +2.2 [+0.4, +4.8] | 0/11, p=0.001 |
| all | M+inv vs B1 | +1.0 [-1.6, +3.8] | 4/9, p=0.267 |
| all | M-frozen vs B0 | +1.8 [-1.4, +5.2] | 4/13, p=0.049 |
| all | M-frozen vs B1 | +0.6 [+0.0, +1.4] | 0/3, p=0.250 |
| all | M-mean vs B0 | -2.4 [-6.2, +1.2] | 18/6, p=0.023 |
| all | M-mean vs B1-mean | -1.2 [-4.4, +1.6] | 11/5, p=0.210 |
| all | M+inv-mean vs B0 | +0.4 [-1.4, +3.0] | 4/6, p=0.754 |
| all | M+inv-mean vs B1-mean | +1.6 [-0.6, +4.6] | 2/10, p=0.039 |
| all | M-frozen-mean vs B0 | +0.2 [-2.8, +3.2] | 6/7, p=1.000 |
| all | M-frozen-mean vs B1-mean | +1.4 [+0.0, +3.6] | 0/7, p=0.016 |
| cross_doc | M vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-frozen vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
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
| cross_either | M-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M+inv-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M+inv-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-frozen-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| intra | M vs B0 | +1.6 [-0.8, +4.2] | 3/11, p=0.057 |
| intra | M vs B1 | +0.4 [-1.8, +2.2] | 4/6, p=0.754 |
| intra | M+inv vs B0 | +2.2 [+0.4, +4.6] | 0/11, p=0.001 |
| intra | M+inv vs B1 | +1.0 [-1.6, +3.8] | 4/9, p=0.267 |
| intra | M-frozen vs B0 | +1.8 [-1.2, +5.2] | 4/13, p=0.049 |
| intra | M-frozen vs B1 | +0.6 [+0.0, +1.2] | 0/3, p=0.250 |
| intra | M-mean vs B0 | -2.4 [-6.0, +1.4] | 18/6, p=0.023 |
| intra | M-mean vs B1-mean | -1.2 [-4.4, +1.8] | 11/5, p=0.210 |
| intra | M+inv-mean vs B0 | +0.4 [-1.4, +2.8] | 4/6, p=0.754 |
| intra | M+inv-mean vs B1-mean | +1.6 [-0.6, +4.4] | 2/10, p=0.039 |
| intra | M-frozen-mean vs B0 | +0.2 [-2.8, +3.0] | 6/7, p=1.000 |
| intra | M-frozen-mean vs B1-mean | +1.4 [+0.0, +3.4] | 0/7, p=0.016 |

### at_0.5

| subset (n) | B0 | B1 | B1-mean | B2 | M | M+inv | M-frozen | M-mean | M+inv-mean | M-frozen-mean |
|---|---|---|---|---|---|---|---|---|---|---|
| all (36) | 28.8 ± 0.4 | 18.6 ± 0.5 | 19.8 ± 1.5 | 25.8 ± 0.4 | 22.6 ± 1.9 | 27.8 ± 1.2 | 18.6 ± 0.5 | 19.6 ± 1.6 | 27.8 ± 0.7 | 19.8 ± 1.5 |
| cross_doc (11) | 11.0 ± 0.0 | 9.0 ± 0.0 | 9.8 ± 0.4 | 10.0 ± 0.0 | 10.2 ± 0.4 | 11.0 ± 0.0 | 9.0 ± 0.0 | 9.2 ± 0.4 | 11.0 ± 0.0 | 9.8 ± 0.4 |
| cross_either (17) | 17.0 ± 0.0 | 14.0 ± 0.0 | 14.8 ± 0.4 | 15.0 ± 0.0 | 15.8 ± 0.7 | 16.4 ± 0.5 | 14.0 ± 0.0 | 14.8 ± 0.7 | 16.4 ± 0.5 | 14.8 ± 0.4 |
| intra (19) | 11.8 ± 0.4 | 4.6 ± 0.5 | 5.0 ± 1.3 | 10.8 ± 0.4 | 6.8 ± 1.2 | 11.4 ± 0.8 | 4.6 ± 0.5 | 4.8 ± 1.0 | 11.4 ± 0.5 | 5.0 ± 1.3 |

| subset | comparison | difference [CI] | McNemar |
|---|---|---|---|
| all | M vs B0 | -6.2 [-10.4, -2.6] | 32/1, p=0.000 |
| all | M vs B1 | +4.0 [+1.6, +7.0] | 0/20, p=0.000 |
| all | M+inv vs B0 | -1.0 [-3.0, +0.4] | 6/1, p=0.125 |
| all | M+inv vs B1 | +9.2 [+4.6, +14.2] | 0/46, p=0.000 |
| all | M-frozen vs B0 | -10.2 [-15.6, -5.4] | 51/0, p=0.000 |
| all | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| all | M-mean vs B0 | -9.2 [-14.0, -4.8] | 46/0, p=0.000 |
| all | M-mean vs B1-mean | -0.2 [-3.2, +2.2] | 12/11, p=1.000 |
| all | M+inv-mean vs B0 | -1.0 [-2.6, +0.0] | 5/0, p=0.062 |
| all | M+inv-mean vs B1-mean | +8.0 [+3.8, +12.8] | 2/42, p=0.000 |
| all | M-frozen-mean vs B0 | -9.0 [-14.0, -4.6] | 46/1, p=0.000 |
| all | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M vs B0 | -0.8 [-2.4, +0.0] | 4/0, p=0.125 |
| cross_doc | M vs B1 | +1.2 [+0.0, +3.2] | 0/6, p=0.031 |
| cross_doc | M+inv vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv vs B1 | +2.0 [+0.0, +5.0] | 0/10, p=0.002 |
| cross_doc | M-frozen vs B0 | -2.0 [-5.0, +0.0] | 10/0, p=0.002 |
| cross_doc | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-mean vs B0 | -1.8 [-4.4, +0.0] | 9/0, p=0.004 |
| cross_doc | M-mean vs B1-mean | -0.6 [-2.8, +0.8] | 5/2, p=0.453 |
| cross_doc | M+inv-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv-mean vs B1-mean | +1.2 [+0.0, +3.2] | 0/6, p=0.031 |
| cross_doc | M-frozen-mean vs B0 | -1.2 [-3.2, +0.0] | 6/0, p=0.031 |
| cross_doc | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M vs B0 | -1.2 [-3.2, +0.0] | 6/0, p=0.031 |
| cross_either | M vs B1 | +1.8 [+0.0, +4.4] | 0/9, p=0.004 |
| cross_either | M+inv vs B0 | -0.6 [-1.8, +0.0] | 3/0, p=0.250 |
| cross_either | M+inv vs B1 | +2.4 [+0.0, +5.4] | 0/12, p=0.000 |
| cross_either | M-frozen vs B0 | -3.0 [-6.0, +0.0] | 15/0, p=0.000 |
| cross_either | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-mean vs B0 | -2.2 [-4.8, +0.0] | 11/0, p=0.001 |
| cross_either | M-mean vs B1-mean | +0.0 [-2.6, +2.2] | 5/5, p=1.000 |
| cross_either | M+inv-mean vs B0 | -0.6 [-1.8, +0.0] | 3/0, p=0.250 |
| cross_either | M+inv-mean vs B1-mean | +1.6 [+0.0, +4.0] | 0/8, p=0.008 |
| cross_either | M-frozen-mean vs B0 | -2.2 [-5.2, +0.0] | 11/0, p=0.001 |
| cross_either | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| intra | M vs B0 | -5.0 [-8.6, -1.8] | 26/1, p=0.000 |
| intra | M vs B1 | +2.2 [+0.8, +3.8] | 0/11, p=0.001 |
| intra | M+inv vs B0 | -0.4 [-1.8, +0.6] | 3/1, p=0.625 |
| intra | M+inv vs B1 | +6.8 [+3.2, +10.6] | 0/34, p=0.000 |
| intra | M-frozen vs B0 | -7.2 [-11.0, -3.4] | 36/0, p=0.000 |
| intra | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| intra | M-mean vs B0 | -7.0 [-10.8, -3.4] | 35/0, p=0.000 |
| intra | M-mean vs B1-mean | -0.2 [-1.6, +1.2] | 7/6, p=1.000 |
| intra | M+inv-mean vs B0 | -0.4 [-1.2, +0.0] | 2/0, p=0.500 |
| intra | M+inv-mean vs B1-mean | +6.4 [+2.8, +10.2] | 2/34, p=0.000 |
| intra | M-frozen-mean vs B0 | -6.8 [-10.6, -3.2] | 35/1, p=0.000 |
| intra | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |

### at_1.0

| subset (n) | B0 | B1 | B1-mean | B2 | M | M+inv | M-frozen | M-mean | M+inv-mean | M-frozen-mean |
|---|---|---|---|---|---|---|---|---|---|---|
| all (36) | 29.2 ± 0.7 | 20.8 ± 1.9 | 22.0 ± 0.6 | 27.0 ± 0.9 | 24.8 ± 2.3 | 29.2 ± 1.3 | 20.8 ± 1.9 | 23.0 ± 0.9 | 29.4 ± 1.0 | 22.6 ± 0.8 |
| cross_doc (11) | 11.0 ± 0.0 | 9.6 ± 0.5 | 10.0 ± 0.0 | 10.6 ± 0.5 | 10.6 ± 0.5 | 11.0 ± 0.0 | 9.6 ± 0.5 | 9.6 ± 0.5 | 11.0 ± 0.0 | 10.0 ± 0.0 |
| cross_either (17) | 17.0 ± 0.0 | 14.6 ± 0.5 | 15.0 ± 0.0 | 15.6 ± 0.5 | 16.4 ± 0.8 | 16.8 ± 0.4 | 14.6 ± 0.5 | 15.6 ± 0.5 | 17.0 ± 0.0 | 15.6 ± 0.5 |
| intra (19) | 12.2 ± 0.7 | 6.2 ± 1.5 | 7.0 ± 0.6 | 11.4 ± 0.5 | 8.4 ± 1.7 | 12.4 ± 1.0 | 6.2 ± 1.5 | 7.4 ± 0.5 | 12.4 ± 1.0 | 7.0 ± 0.6 |

| subset | comparison | difference [CI] | McNemar |
|---|---|---|---|
| all | M vs B0 | -4.4 [-7.8, -1.4] | 25/3, p=0.000 |
| all | M vs B1 | +4.0 [+1.6, +6.8] | 1/21, p=0.000 |
| all | M+inv vs B0 | +0.0 [-0.8, +1.0] | 3/3, p=1.000 |
| all | M+inv vs B1 | +8.4 [+4.2, +13.0] | 0/42, p=0.000 |
| all | M-frozen vs B0 | -8.4 [-13.4, -4.0] | 44/2, p=0.000 |
| all | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| all | M-mean vs B0 | -6.2 [-10.6, -2.2] | 34/3, p=0.000 |
| all | M-mean vs B1-mean | +1.0 [-3.0, +5.0] | 13/18, p=0.473 |
| all | M+inv-mean vs B0 | +0.2 [-0.6, +1.2] | 2/3, p=1.000 |
| all | M+inv-mean vs B1-mean | +7.4 [+3.2, +12.2] | 1/38, p=0.000 |
| all | M-frozen-mean vs B0 | -6.6 [-11.2, -2.8] | 34/1, p=0.000 |
| all | M-frozen-mean vs B1-mean | +0.6 [+0.0, +1.8] | 0/3, p=0.250 |
| cross_doc | M vs B0 | -0.4 [-1.2, +0.0] | 2/0, p=0.500 |
| cross_doc | M vs B1 | +1.0 [+0.0, +2.4] | 0/5, p=0.062 |
| cross_doc | M+inv vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv vs B1 | +1.4 [+0.0, +3.6] | 0/7, p=0.016 |
| cross_doc | M-frozen vs B0 | -1.4 [-3.6, +0.0] | 7/0, p=0.016 |
| cross_doc | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-mean vs B0 | -1.4 [-3.4, +0.0] | 7/0, p=0.016 |
| cross_doc | M-mean vs B1-mean | -0.4 [-2.4, +1.2] | 4/2, p=0.688 |
| cross_doc | M+inv-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv-mean vs B1-mean | +1.0 [+0.0, +3.0] | 0/5, p=0.062 |
| cross_doc | M-frozen-mean vs B0 | -1.0 [-3.0, +0.0] | 5/0, p=0.062 |
| cross_doc | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M vs B0 | -0.6 [-1.6, +0.0] | 3/0, p=0.250 |
| cross_either | M vs B1 | +1.8 [+0.0, +4.0] | 0/9, p=0.004 |
| cross_either | M+inv vs B0 | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_either | M+inv vs B1 | +2.2 [+0.0, +5.0] | 0/11, p=0.001 |
| cross_either | M-frozen vs B0 | -2.4 [-5.4, +0.0] | 12/0, p=0.000 |
| cross_either | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-mean vs B0 | -1.4 [-3.6, +0.0] | 7/0, p=0.016 |
| cross_either | M-mean vs B1-mean | +0.6 [-2.0, +3.4] | 4/7, p=0.549 |
| cross_either | M+inv-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M+inv-mean vs B1-mean | +2.0 [+0.0, +5.0] | 0/10, p=0.002 |
| cross_either | M-frozen-mean vs B0 | -1.4 [-3.8, +0.0] | 7/0, p=0.016 |
| cross_either | M-frozen-mean vs B1-mean | +0.6 [+0.0, +1.8] | 0/3, p=0.250 |
| intra | M vs B0 | -3.8 [-7.0, -1.0] | 22/3, p=0.000 |
| intra | M vs B1 | +2.2 [+0.8, +4.0] | 1/12, p=0.003 |
| intra | M+inv vs B0 | +0.2 [-0.6, +1.2] | 2/3, p=1.000 |
| intra | M+inv vs B1 | +6.2 [+2.8, +9.8] | 0/31, p=0.000 |
| intra | M-frozen vs B0 | -6.0 [-9.8, -2.4] | 32/2, p=0.000 |
| intra | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| intra | M-mean vs B0 | -4.8 [-8.6, -1.4] | 27/3, p=0.000 |
| intra | M-mean vs B1-mean | +0.4 [-2.8, +3.6] | 9/11, p=0.824 |
| intra | M+inv-mean vs B0 | +0.2 [-0.6, +1.2] | 2/3, p=1.000 |
| intra | M+inv-mean vs B1-mean | +5.4 [+2.0, +9.2] | 1/28, p=0.000 |
| intra | M-frozen-mean vs B0 | -5.2 [-9.0, -1.8] | 27/1, p=0.000 |
| intra | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |

### at_2.0

| subset (n) | B0 | B1 | B1-mean | B2 | M | M+inv | M-frozen | M-mean | M+inv-mean | M-frozen-mean |
|---|---|---|---|---|---|---|---|---|---|---|
| all (36) | 30.4 ± 0.5 | 29.2 ± 2.9 | 24.6 ± 2.1 | 31.2 ± 1.5 | 28.6 ± 1.4 | 30.6 ± 1.0 | 29.2 ± 2.9 | 26.6 ± 0.5 | 30.2 ± 0.4 | 26.2 ± 2.4 |
| cross_doc (11) | 11.0 ± 0.0 | 10.8 ± 0.4 | 10.4 ± 0.5 | 11.0 ± 0.0 | 11.0 ± 0.0 | 11.0 ± 0.0 | 10.8 ± 0.4 | 10.8 ± 0.4 | 11.0 ± 0.0 | 10.4 ± 0.5 |
| cross_either (17) | 17.0 ± 0.0 | 16.4 ± 0.8 | 15.6 ± 0.8 | 16.6 ± 0.5 | 16.8 ± 0.4 | 16.8 ± 0.4 | 16.4 ± 0.8 | 16.8 ± 0.4 | 17.0 ± 0.0 | 16.2 ± 0.7 |
| intra (19) | 13.4 ± 0.5 | 12.8 ± 2.1 | 9.0 ± 1.3 | 14.6 ± 1.0 | 11.8 ± 1.3 | 13.8 ± 0.7 | 12.8 ± 2.1 | 9.8 ± 0.4 | 13.2 ± 0.4 | 10.0 ± 1.8 |

| subset | comparison | difference [CI] | McNemar |
|---|---|---|---|
| all | M vs B0 | -1.8 [-5.2, +1.4] | 15/6, p=0.078 |
| all | M vs B1 | -0.6 [-2.4, +1.0] | 12/9, p=0.664 |
| all | M+inv vs B0 | +0.2 [-2.0, +2.4] | 5/6, p=1.000 |
| all | M+inv vs B1 | +1.4 [-1.2, +4.4] | 8/15, p=0.210 |
| all | M-frozen vs B0 | -1.2 [-4.6, +2.4] | 15/9, p=0.307 |
| all | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| all | M-mean vs B0 | -3.8 [-8.2, +0.4] | 24/5, p=0.001 |
| all | M-mean vs B1-mean | +2.0 [-0.8, +5.2] | 6/16, p=0.052 |
| all | M+inv-mean vs B0 | -0.2 [-2.8, +2.6] | 6/5, p=1.000 |
| all | M+inv-mean vs B1-mean | +5.6 [+1.8, +10.0] | 2/30, p=0.000 |
| all | M-frozen-mean vs B0 | -4.2 [-8.0, -1.0] | 24/3, p=0.000 |
| all | M-frozen-mean vs B1-mean | +1.6 [+0.0, +3.6] | 0/8, p=0.008 |
| cross_doc | M vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M vs B1 | +0.2 [+0.0, +0.6] | 0/1, p=1.000 |
| cross_doc | M+inv vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv vs B1 | +0.2 [+0.0, +0.6] | 0/1, p=1.000 |
| cross_doc | M-frozen vs B0 | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_doc | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M-mean vs B0 | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_doc | M-mean vs B1-mean | +0.4 [-0.6, +1.8] | 1/3, p=0.625 |
| cross_doc | M+inv-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_doc | M+inv-mean vs B1-mean | +0.6 [+0.0, +1.8] | 0/3, p=0.250 |
| cross_doc | M-frozen-mean vs B0 | -0.6 [-1.8, +0.0] | 3/0, p=0.250 |
| cross_doc | M-frozen-mean vs B1-mean | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M vs B0 | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_either | M vs B1 | +0.4 [+0.0, +1.0] | 1/3, p=0.625 |
| cross_either | M+inv vs B0 | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_either | M+inv vs B1 | +0.4 [+0.0, +1.0] | 1/3, p=0.625 |
| cross_either | M-frozen vs B0 | -0.6 [-1.6, +0.0] | 3/0, p=0.250 |
| cross_either | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M-mean vs B0 | -0.2 [-0.6, +0.0] | 1/0, p=1.000 |
| cross_either | M-mean vs B1-mean | +1.2 [-0.4, +3.4] | 1/7, p=0.070 |
| cross_either | M+inv-mean vs B0 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| cross_either | M+inv-mean vs B1-mean | +1.4 [+0.0, +3.6] | 0/7, p=0.016 |
| cross_either | M-frozen-mean vs B0 | -0.8 [-2.2, +0.0] | 4/0, p=0.125 |
| cross_either | M-frozen-mean vs B1-mean | +0.6 [+0.0, +1.8] | 0/3, p=0.250 |
| intra | M vs B0 | -1.6 [-4.8, +1.4] | 14/6, p=0.115 |
| intra | M vs B1 | -1.0 [-2.8, +0.6] | 11/6, p=0.332 |
| intra | M+inv vs B0 | +0.4 [-1.8, +2.4] | 4/6, p=0.754 |
| intra | M+inv vs B1 | +1.0 [-1.6, +3.8] | 7/12, p=0.359 |
| intra | M-frozen vs B0 | -0.6 [-4.0, +2.8] | 12/9, p=0.664 |
| intra | M-frozen vs B1 | +0.0 [+0.0, +0.0] | 0/0, p=1.000 |
| intra | M-mean vs B0 | -3.6 [-7.6, +0.6] | 23/5, p=0.001 |
| intra | M-mean vs B1-mean | +0.8 [-1.2, +3.4] | 5/9, p=0.424 |
| intra | M+inv-mean vs B0 | -0.2 [-2.8, +2.6] | 6/5, p=1.000 |
| intra | M+inv-mean vs B1-mean | +4.2 [+0.8, +7.8] | 2/23, p=0.000 |
| intra | M-frozen-mean vs B0 | -3.4 [-6.8, -0.4] | 20/3, p=0.000 |
| intra | M-frozen-mean vs B1-mean | +1.0 [+0.0, +2.6] | 0/5, p=0.062 |

### Operating statistics (default threshold)

| variant | FA/h | window FPR | median MTTD s | zone acc. | asset acc. |
|---|---|---|---|---|---|
| B0 | 2.14 ± 0.52 | 0.0309 ± 0.0094 | 31 ± 7 | 0.82 ± 0.04 | 0.76 ± 0.05 |
| B1 | 3.80 ± 0.88 | 0.4745 ± 0.0334 | 24 ± 0 | 0.63 ± 0.03 | 0.63 ± 0.03 |
| B1-mean | 2.59 ± 0.36 | 0.1364 ± 0.0375 | 39 ± 8 | 0.71 ± 0.02 | 0.68 ± 0.04 |
| B2 | 3.82 ± 0.88 | 0.4747 ± 0.0334 | 24 ± 0 | 0.63 ± 0.03 | 0.63 ± 0.03 |
| M | 4.86 ± 0.32 | 0.2517 ± 0.0896 | 24 ± 0 | 0.73 ± 0.04 | 0.69 ± 0.04 |
| M+inv | 4.88 ± 0.32 | 0.2518 ± 0.0896 | 24 ± 0 | 0.73 ± 0.04 | 0.69 ± 0.04 |
| M-frozen | 4.40 ± 0.78 | 0.4818 ± 0.0317 | 24 ± 0 | 0.59 ± 0.05 | 0.58 ± 0.05 |
| M-mean | 2.78 ± 0.38 | 0.0899 ± 0.0568 | 37 ± 11 | 0.75 ± 0.03 | 0.75 ± 0.04 |
| M+inv-mean | 2.80 ± 0.38 | 0.0901 ± 0.0568 | 24 ± 0 | 0.75 ± 0.03 | 0.75 ± 0.04 |
| M-frozen-mean | 2.72 ± 0.34 | 0.1381 ± 0.0370 | 40 ± 8 | 0.65 ± 0.02 | 0.62 ± 0.03 |

### Zone localisation, paired

| comparison | pairs | mean difference [CI] |
|---|---|---|
| M vs B0 | 127 | -0.06 [-0.13, +0.02] |
| M vs B1 | 155 | +0.10 [+0.03, +0.18] |
| M+inv vs B0 | 127 | -0.06 [-0.13, +0.02] |
| M+inv vs B1 | 155 | +0.10 [+0.03, +0.18] |
| M-frozen vs B0 | 127 | -0.22 [-0.31, -0.13] |
| M-frozen vs B1 | 159 | -0.03 [-0.06, +0.01] |
| M-mean vs B0 | 118 | -0.08 [-0.17, -0.01] |
| M-mean vs B1-mean | 136 | +0.10 [+0.03, +0.17] |
| M+inv-mean vs B0 | 118 | -0.08 [-0.17, -0.01] |
| M+inv-mean vs B1-mean | 136 | +0.10 [+0.03, +0.17] |
| M-frozen-mean vs B0 | 126 | -0.20 [-0.29, -0.10] |
| M-frozen-mean vs B1-mean | 147 | -0.03 [-0.05, -0.01] |

### Reframed H1 (DESIGN 5.5)

- M: M−B1 at 1 FA/h +4.0 (p=0.000) → True; M−B0 -4.4 → False; localisation vs B1 CI low 0.025806451612903226 → True; **H1 not met**
- M-mean: M−B1 at 1 FA/h +1.0 (p=0.473) → False; M−B0 -6.2 → False; localisation vs B1 CI low 0.029411764705882353 → True; **H1 not met**
