"""Public pickup points only. Search origins are used just for the query."""
import math
from .security import Invalid, require, number
from .storage import CITIES

def coordinates(data):
    try:
        if any(isinstance(data[k],bool) for k in ('lat','lng')):
            raise ValueError
        lat,lng=float(data['lat']),float(data['lng'])
    except (KeyError,ValueError,TypeError,OverflowError):
        raise Invalid("Enter both latitude and longitude.",400) from None
    require(math.isfinite(lat) and math.isfinite(lng) and -90<=lat<=90 and -180<=lng<=180,
            "Invalid coordinates.",400)
    return lat,lng

def pickup(product,data):
    for key in ('lat','lng','point_source'):
        product.pop(key,None)
    if any(data.get(k) not in (None,'') for k in ('lat','lng')):
        lat,lng=coordinates(data)
        product.update(lat=round(lat,3),lng=round(lng,3),point_source='pickup')
    elif product['city'] in CITIES:
        lat,lng=CITIES[product['city']]
        product.update(lat=lat,lng=lng,point_source='city')

def nearby(db,data):
    lat,lng=coordinates(data)
    meters=number(data,'meters',100,100000)
    return {'matches':db.nearby(lat,lng,meters)}
