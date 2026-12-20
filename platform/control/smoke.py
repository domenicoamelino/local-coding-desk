from portal import *
from urllib.error import HTTPError
from urllib.parse import urlencode
addr='http://127.0.0.1:14105'
auth='Basic '+base64.b64encode(('operator:'+(STATE/'operator').read_text().strip()).encode()).decode()
def send(data=None,origin=addr):
 try:
  with urlopen(Request('http://127.0.0.1:4105/',headers={'Host':addr[7:],'Authorization':auth,'Origin':origin,'Content-Type':'application/x-www-form-urlencoded'},data=urlencode(data).encode() if data else None),timeout=30) as res:return res.status,res.read().decode()
 except HTTPError as e:return e.code,''
code,src=send();assert code==200
nonce=re.search(r'name=csrf value="([^"]+)',src)[1]
assert send(dict(csrf=nonce,op='review',task='demo'),'http://127.0.0.1:14106')[0]==403
assert send(dict(op='review',task='demo'))[0]==403
print('Cross-origin POST and missing CSRF denied')
code,src=send(dict(op='packages',task='smoke-empty',csrf=nonce))
key=re.search(r'name=token value="([^"]+)',src)[1]
fields=dict(csrf=nonce,op='confirm',token=key,phrase='NO')
assert 'Approval required' in send(fields)[1]
assert 'Blocked or failed' in send(fields)[1]
print('Incorrect confirmation and approval replay rejected')
assert not (STATE/'projects/smoke-empty/js').exists()
print('No packages provisioned after refusal')
