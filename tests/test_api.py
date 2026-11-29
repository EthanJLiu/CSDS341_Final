from .conftest import session_csrf


def login(c, username='maya', password='demo12345'):
    r = c.post('/api/login',json={'username':username,'password':password},headers=session_csrf(c))
    assert r.status_code == 200, r.text
    return session_csrf(c)


def test_public_endpoints(client):
    assert client.get('/api/health').json()['status'] == 'ok'
    assert len(client.get('/api/categories').json()) == 8
    assert len(client.get('/api/products?category_id=1').json()) > 0
    assert len(client.get('/api/loadouts').json()['results']) > 0
    assert client.get('/api/insights').json()['stats']['loadouts'] > 300


def test_private_loadout_is_not_public(client):
    assert client.get('/api/loadouts/1').status_code == 404
    assert client.get('/api/loadouts/2').status_code == 200
    assert client.get('/api/loadouts?mine=true').status_code == 401


def test_auth_and_csrf(client):
    bad=client.post('/api/login',json={'username':'maya','password':'wrongpass'})
    assert bad.status_code == 403
    bad=client.post('/api/login',json={'username':'maya','password':'wrongpass'},headers=session_csrf(client))
    assert bad.status_code == 401
    login(client)
    assert client.get('/api/loadouts?mine=true').status_code == 200
    client.post('/api/logout',headers=session_csrf(client))
    assert client.get('/api/session').json()['user'] is None


def test_register_and_duplicate_username(client):
    identity = {'username':'new_builder341','display_name':'Test Builder','password':'qualityPassword!123'}
    r=client.post('/api/register',json=identity,headers=session_csrf(client))
    assert r.status_code == 201, r.text
    assert client.get('/api/session').json()['user']['username'] == 'new_builder341'
    client.post('/api/logout',headers=session_csrf(client))
    assert client.post('/api/register',json=identity,headers=session_csrf(client)).status_code == 409


def test_create_edit_delete_and_ownership(client):
    auth = login(client)
    cat=client.get('/api/categories').json()[0]
    product=client.get(f'/api/products?category_id={cat["id"]}').json()[0]
    data={'title':'Test Loadout 341','description':'Test transaction workflow',
          'visibility':'private','category_id':cat['id'],
          'items':[{'product_id':product['id'],'quantity':2}]}
    r=client.post('/api/loadouts',json=data,headers=auth)
    assert r.status_code == 201, r.text
    kit=r.json();id=kit['id']
    assert kit['total_cents']==product['price_cents']*2
    assert client.get(f'/api/loadouts/{id}').status_code == 200
    data['title']='Updated Test Kit'
    edit=client.put(f'/api/loadouts/{id}',json=data,headers=auth)
    assert edit.status_code == 200, edit.text
    assert edit.json()['title']=='Updated Test Kit'
    client.post('/api/logout',headers=session_csrf(client))
    assert client.get(f'/api/loadouts/{id}').status_code == 404
    auth=login(client,'leo')
    assert client.put(f'/api/loadouts/{id}',json=data,headers=auth).status_code == 404
    client.post('/api/logout',headers=auth)
    auth=login(client)
    assert client.delete(f'/api/loadouts/{id}',headers=auth).status_code == 200
    assert client.get(f'/api/loadouts/{id}').status_code == 404


def test_invalid_products_and_duplicate_items(client):
    auth=login(client)
    data={'title':'Invalid Data Kit','description':'','category_id':1,
          'items':[{'product_id':2,'quantity':1}]}
    assert client.post('/api/loadouts',json=data,headers=auth).status_code == 422
    data['items']=[{'product_id':1,'quantity':1},{'product_id':1,'quantity':2}]
    assert client.post('/api/loadouts',json=data,headers=auth).status_code == 422
    data['items']=[{'product_id':1,'quantity':0}]
    assert client.post('/api/loadouts',json=data,headers=auth).status_code == 422


def test_favorites_reviews_and_recommendations(client):
    auth=login(client)
    assert client.post('/api/loadouts/2/favorite',headers=auth).status_code == 200
    assert client.get('/api/loadouts/2').json()['is_favorited'] is True
    assert client.post('/api/loadouts/2/favorite',headers=auth).status_code == 200
    assert client.get('/api/loadouts/2').json()['is_favorited'] is False
    r=client.post('/api/loadouts/2/review',json={'rating':5,'comment':'Nice build!'},headers=auth)
    assert r.status_code == 200, r.text
    assert client.post('/api/loadouts/2/review',json={'rating':3,'comment':'Updated'},headers=auth).status_code == 200
    assert client.get('/api/loadouts/2').json()['reviews'][0]['rating'] == 3
    assert client.post('/api/loadouts/2/review',json={'rating':6,'comment':''},headers=auth).status_code == 422
    original = client.get('/api/loadouts/2').json()
    ids={p['id'] for p in original['items']}
    recs=client.get('/api/loadouts/2/recommendations').json()
    assert len(recs)>0
    assert all(p['id'] not in ids and p['category_id'] == original['category']['id'] for p in recs)


def test_category_filter_and_insights(client):
    rows=client.get('/api/loadouts?category=gaming&sort=recent').json()['results']
    assert rows and all(r['category_slug']=='gaming' for r in rows)
    r=client.get('/api/loadouts?sort=invalid')
    assert r.status_code==422
    assert client.get('/api/insights').json()['popular_products']
