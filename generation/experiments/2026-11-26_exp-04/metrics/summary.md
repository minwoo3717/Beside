| arm | n | furColorDeltaE | furHueErrorDeg | seamGreenRatio@mip1 | seamGreenRatio@mip2 | seamGreenRatio@mip3 | sameDogId | shapeDeltaPct | chance (1/dogs) |
|---|---|---|---|---|---|---|---|---|---|
| off | 12 | 13.747 | 32.324 | 0.108 | 0.078 | 0.075 | 0.333 | 1.225 | 0.167 |
| off+pad | 12 | 13.747 | 32.324 | 0.068 | 0.027 | 0.013 | 0.333 | 1.225 | 0.167 |
| keep | 12 | 13.970 | 32.454 | 0.105 | 0.076 | 0.075 | 0.444 | 0.692 | 0.167 |
| keep+pad | 12 | 13.970 | 32.454 | 0.064 | 0.025 | 0.013 | 0.444 | 0.692 | 0.167 |
| remove (baseline) | 12 | 12.235 | 35.185 | 0.105 | 0.075 | 0.074 | 0.333 | 0.000 | 0.167 |
| remove+pad | 12 | 12.235 | 35.185 | 0.063 | 0.025 | 0.012 | 0.333 | 0.000 | 0.167 |

Paired per photo vs remove (diff = arm - remove; improve/same/worse in the metric's direction, 'same' = within the tolerance; two-sided sign test on improve vs worse):

| arm | metric | n | mean diff | improve | same | worse | sign p |
|---|---|---|---|---|---|---|---|
| off | furColorDeltaE | 12 | 1.5117 | 5 | 0 | 7 | 0.7744 |
| off | furHueErrorDeg | 12 | -2.8606 | 4 | 3 | 5 | 1.0000 |
| off | seamGreenRatio@mip1 | 12 | 0.0029 | 2 | 6 | 4 | 0.6875 |
| off | seamGreenRatio@mip2 | 12 | 0.0028 | 0 | 9 | 3 | 0.2500 |
| off | seamGreenRatio@mip3 | 12 | 0.0016 | 2 | 7 | 3 | 1.0000 |
| off | sameDogId | 9 | 0.0000 | 3 | 3 | 3 | 1.0000 |
| off+pad | furColorDeltaE | 12 | 1.5117 | 5 | 0 | 7 | 0.7744 |
| off+pad | furHueErrorDeg | 12 | -2.8606 | 4 | 3 | 5 | 1.0000 |
| off+pad | seamGreenRatio@mip1 | 12 | -0.0366 | 12 | 0 | 0 | 0.0005 |
| off+pad | seamGreenRatio@mip2 | 12 | -0.0482 | 12 | 0 | 0 | 0.0005 |
| off+pad | seamGreenRatio@mip3 | 12 | -0.0606 | 12 | 0 | 0 | 0.0005 |
| off+pad | sameDogId | 9 | 0.0000 | 3 | 3 | 3 | 1.0000 |
| keep | furColorDeltaE | 12 | 1.7347 | 5 | 1 | 6 | 1.0000 |
| keep | furHueErrorDeg | 12 | -2.7306 | 5 | 2 | 5 | 1.0000 |
| keep | seamGreenRatio@mip1 | 12 | 0.0001 | 1 | 9 | 2 | 1.0000 |
| keep | seamGreenRatio@mip2 | 12 | 0.0012 | 1 | 9 | 2 | 1.0000 |
| keep | seamGreenRatio@mip3 | 12 | 0.0013 | 1 | 8 | 3 | 0.6250 |
| keep | sameDogId | 9 | 0.1111 | 3 | 4 | 2 | 1.0000 |
| keep+pad | furColorDeltaE | 12 | 1.7347 | 5 | 1 | 6 | 1.0000 |
| keep+pad | furHueErrorDeg | 12 | -2.7306 | 5 | 2 | 5 | 1.0000 |
| keep+pad | seamGreenRatio@mip1 | 12 | -0.0413 | 12 | 0 | 0 | 0.0005 |
| keep+pad | seamGreenRatio@mip2 | 12 | -0.0501 | 12 | 0 | 0 | 0.0005 |
| keep+pad | seamGreenRatio@mip3 | 12 | -0.0609 | 12 | 0 | 0 | 0.0005 |
| keep+pad | sameDogId | 9 | 0.1111 | 3 | 4 | 2 | 1.0000 |
| remove+pad | furColorDeltaE | 12 | 0.0000 | 0 | 12 | 0 | 1.0000 |
| remove+pad | furHueErrorDeg | 12 | 0.0000 | 0 | 12 | 0 | 1.0000 |
| remove+pad | seamGreenRatio@mip1 | 12 | -0.0423 | 12 | 0 | 0 | 0.0005 |
| remove+pad | seamGreenRatio@mip2 | 12 | -0.0500 | 12 | 0 | 0 | 0.0005 |
| remove+pad | seamGreenRatio@mip3 | 12 | -0.0614 | 12 | 0 | 0 | 0.0005 |
| remove+pad | sameDogId | 9 | 0.0000 | 0 | 9 | 0 | 1.0000 |
