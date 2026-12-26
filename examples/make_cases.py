"""Build the invented data for the retention, pricing and tracking cases, plus key.txt with the answers.

Usage: python3 make_cases.py OUTPUT_FOLDER
"""
import os
import csv,random,sys
from datetime import date,timedelta,datetime
random.seed(21); R=random.random; root=sys.argv[1]
for d in ("retention","pricing","tracking"): os.makedirs(f"{root}/{d}",exist_ok=True)
def w(p,h,rows):
    with open(f"{root}/{p}","w",newline="") as f: c=csv.writer(f);c.writerow(h);c.writerows(rows)
key=[]
# RETENTION: late first delivery hurts; loyalty joined after 2nd order (reverse causality); last cohort immature
end=date(2030,6,30); orders=[];cust=[]; st={}
for i in range(6000):
    d=date(2030,1,1)+timedelta(days=random.randrange(181)); u=f"c{i:05d}"
    late=R()<.25; p=.22 if late else .38
    rep=R()<p; d2=d+timedelta(days=min(30,1+int(random.expovariate(1/11)))) if rep else None
    orders.append((u,d,round(random.uniform(25,60),2)))
    if d2 and d2<=end: orders.append((u,d2,round(random.uniform(25,60),2)))
    seen=bool(d2 and d2<=end)
    loy=d2+timedelta(days=random.randrange(0,4)) if seen and R()<.6 else (d+timedelta(days=random.randrange(1,25)) if R()<.05 else None)
    if loy and loy>end: loy=None
    cust.append((u,d,"yes" if late else "no",loy or ""))
    if d+timedelta(days=30)<=end:
        s=st.setdefault(late,[0,0]);s[0]+=1;s[1]+=seen
w("retention/orders.csv",["user","date","amount"],sorted(orders,key=lambda r:r[1]))
w("retention/customers.csv",["user","first_order_date","first_delivery_late","loyalty_joined_date"],cust)
key.append(("retention matured late/on-time",{k:round(v[1]/v[0],4) for k,v in st.items()},st))
# PRICING: SAVE20, min $50, margin 30%; most redeemers already >=50; some trade down; duplicate redemption rows
red=[];pay=[];cnt=dict(already=0,up=0,down=0)
for i in range(1200):
    u=f"b{i:04d}";x=R()
    if x<.62: t='already';usual=random.uniform(50,62);now=usual
    elif x<.80: t='down';usual=random.uniform(68,110);now=random.uniform(50,53)
    else: t='up';usual=random.uniform(34,48);now=random.uniform(50,53)
    cnt[t]+=1
    pay.append((f"p{i:04d}",u,round(usual,2),round(now,2),round(now*.2,2)))
    for k in range(random.choice([1,1,2,3])): red.append((f"r{len(red):05d}",f"p{i:04d}","SAVE20"))
w("pricing/payments_with_code.csv",["payment_id","user","usual_order_before_code","basket_before_discount","discount"],pay)
w("pricing/redemptions.csv",["redemption_id","payment_id","code"],red)
key.append(("pricing",cnt,"redemptions",len(red),"payments",len(pay),"contrib usual",round(sum(p[2]*.3 for p in pay)),"contrib now",round(sum(p[3]*.3-p[4] for p in pay)),"basket",round(sum(p[2] for p in pay)),round(sum(p[3] for p in pay))))
# TRACKING
ev=[];led=[];n=0;agg=dict(dup=0,noid=0,gap=0)
for day in range(1,15):
    for _ in range(300):
        n+=1;t=datetime(2030,5,day,random.randrange(24),random.randrange(60),random.randrange(60));pl=random.choices(["web","android","ios"],[.4,.35,.25])[0]
        u=f"u{random.randrange(3000):04d}";o=f"o{n:05d}";st_=random.choices(["paid","failed"],[.92,.08])[0]
        led.append((o,u,t.isoformat(),pl,st_,round(random.uniform(20,80),2)))
        if day==9 and 2<=t.hour<14: agg['gap']+=st_=="paid";continue
        uid=u
        if pl=="ios" and day>=6: uid="";agg['noid']+=1
        if st_=="paid" or pl=="web":
            ev.append(("order_completed",t.isoformat(),o,uid,pl))
            if pl=="android": ev.append(("order_completed",(t+timedelta(seconds=2)).isoformat(),o,uid,pl));agg['dup']+=1
w("tracking/ledger.csv",["order_id","user_id","created_at","platform","status","amount"],led)
w("tracking/events.csv",["event","timestamp","order_id","user_id","platform"],sorted(ev,key=lambda r:r[1]))
key.append(("tracking",agg,"web failed logged as completed",sum(l[3]=="web" and l[4]=="failed" and not("2030-05-09T02"<=l[2]<"2030-05-09T14") for l in led),"events",len(ev),"paid",sum(l[4]=="paid" for l in led)))
open(f"{root}/key.txt","w").write("\n".join(map(str,key)))
