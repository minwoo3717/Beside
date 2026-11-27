raters: claude-vision

| arm | photos | faceShape | ears | bodyProportion | furColor | pattern | textureArtifacts | mean6 |
|---|---|---|---|---|---|---|---|---|
| remove (baseline) | 12 | 3.45 | 3.42 | 3.25 | 3.67 | 3.25 | 3.00 | 3.35 |
| keep | 12 | 3.45 | 3.33 | 3.25 | 3.25 | 3.00 | 3.08 | 3.26 |
| off | 12 | 3.36 | 3.33 | 3.25 | 3.00 | 2.83 | 2.83 | 3.11 |
| remove+pad | 12 | 3.45 | 3.42 | 3.25 | 3.67 | 3.25 | 3.92 | 3.50 |

Paired per photo vs remove (rater means; diff = arm - remove, higher is better; two-sided sign test on improve vs worse, ties dropped):

| arm | item | n | mean diff | improve | same | worse | sign p |
|---|---|---|---|---|---|---|---|
| keep | faceShape | 11 | 0.00 | 0 | 11 | 0 | 1.0000 |
| keep | ears | 12 | -0.08 | 0 | 11 | 1 | 1.0000 |
| keep | bodyProportion | 12 | 0.00 | 0 | 12 | 0 | 1.0000 |
| keep | furColor | 12 | -0.42 | 1 | 5 | 6 | 0.1250 |
| keep | pattern | 12 | -0.25 | 2 | 5 | 5 | 0.4531 |
| keep | textureArtifacts | 12 | 0.08 | 1 | 11 | 0 | 1.0000 |
| keep | mean6 | 11 | -0.09 | 2 | 4 | 5 | 0.4531 |
| off | faceShape | 11 | -0.09 | 0 | 10 | 1 | 1.0000 |
| off | ears | 12 | -0.08 | 0 | 11 | 1 | 1.0000 |
| off | bodyProportion | 12 | 0.00 | 0 | 12 | 0 | 1.0000 |
| off | furColor | 12 | -0.67 | 1 | 3 | 8 | 0.0391 |
| off | pattern | 12 | -0.42 | 1 | 6 | 5 | 0.2188 |
| off | textureArtifacts | 12 | -0.17 | 0 | 10 | 2 | 0.5000 |
| off | mean6 | 11 | -0.24 | 2 | 2 | 7 | 0.1797 |
| remove+pad | faceShape | 11 | 0.00 | 0 | 11 | 0 | 1.0000 |
| remove+pad | ears | 12 | 0.00 | 0 | 12 | 0 | 1.0000 |
| remove+pad | bodyProportion | 12 | 0.00 | 0 | 12 | 0 | 1.0000 |
| remove+pad | furColor | 12 | 0.00 | 0 | 12 | 0 | 1.0000 |
| remove+pad | pattern | 12 | 0.00 | 0 | 12 | 0 | 1.0000 |
| remove+pad | textureArtifacts | 12 | 0.92 | 11 | 1 | 0 | 0.0010 |
| remove+pad | mean6 | 11 | 0.15 | 10 | 1 | 0 | 0.0020 |
