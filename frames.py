import json,re
s=open('scene.py').read();i=s.index("s0=lambda i");j=s.index("def shot");D=json.load(open('tl.json'));ns={'LN':D['lines']};exec(s[i:j],ns)
SHOTS=[(a,k) for a,k in ns['SH']]
