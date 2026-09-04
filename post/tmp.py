import json
import numpy as np
with open('similarity.json', 'r') as f:
    d = json.load(f)


for k in d:
    print(k, np.mean(d[k]))