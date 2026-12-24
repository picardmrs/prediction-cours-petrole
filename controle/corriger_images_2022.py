import sys,rasterio,numpy as np,pandas as pd
y=sys.argv[1]; d=pd.read_csv(f'{y}/index_images.csv'); d.to_csv(f'{y}/index_brut.csv',index=False)
for i,r in d[d.statut=='claire'].iterrows():
    f=f'{y}/{r.fichier}'
    with rasterio.open(f) as s: b=s.read(); pr=s.profile
    if np.median(b[3])>5000: d.loc[i,'statut']='voilee'; print('ecartee',r.fichier); continue
    if r.date_utc[:10]>='2022-01-25' and str(r.decalage_applique)=='False':
        b=np.where(b>0,np.clip(b.astype(int)-1000,1,None),0).astype(b.dtype)
        with rasterio.open(f,'w',**pr) as w: w.write(b)
        print('decalage retire',r.fichier)
d.to_csv(f'{y}/index_images.csv',index=False)
