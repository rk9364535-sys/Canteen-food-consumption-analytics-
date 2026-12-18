from datetime import date, timedelta, datetime
import random

MENU = [
    ("Idli","Breakfast",30,100),("Masala Dosa","Breakfast",50,80),
    ("Plain Dosa","Breakfast",40,70),("Poori","Breakfast",40,60),
    ("Vada","Breakfast",15,100),("Rice Bath","Breakfast",35,70),
    ("Veg Meals","Lunch",80,90),("South Indian Meals","Lunch",90,80),
    ("Curd Rice","Lunch",40,60),("Lemon Rice","Lunch",40,60),
    ("Chapati","Dinner",30,70),("Parota","Dinner",25,80),
    ("Fried Rice","Dinner",70,60),("Noodles","Dinner",60,60),
    ("Samosa","Snacks",15,100),("Sandwich","Snacks",40,50),
    ("Tea","Beverages",10,150),("Coffee","Beverages",15,120),
    ("Fresh Juice","Beverages",40,50),("Buttermilk","Beverages",20,70)
]
NAMES = ["Aarav","Diya","Ishaan","Ananya","Rohan","Meera","Kiran","Sanjay","Priya","Rahul","Walk-in"]
REASONS = ["Excess preparation","Low customer demand","Unsold leftover food","Food expiry"]

def seed(conn):
    cur = conn.cursor()
    ids = {}
    for name,cat,price,stock in MENU:
        cur.execute("INSERT INTO menu_items(name,category,price,stock,description,available,dataset) VALUES(?,?,?,?,?,?,?)",
                    (name,cat,price,stock,"Sample canteen menu item",1,"demo"))
        ids[name] = cur.lastrowid
    random.seed(17)
    today = date.today()
    for offset in range(29,-1,-1):
        day = today - timedelta(days=offset)
        n = random.randint(1,4)
        for _ in range(n):
            chosen = random.sample(MENU, random.randint(1,3))
            lines = []
            total = 0
            for name,cat,price,stock in chosen:
                qty = random.randint(1,4)
                lines.append((name,price,qty,ids[name]))
                total += price*qty
            status = random.choices(["Completed","Pending","Preparing","Cancelled"],[0.78,0.08,0.08,0.06])[0]
            created = datetime.combine(day, datetime.min.time()).replace(hour=random.randint(8,18), minute=random.randint(0,59)).isoformat(timespec="minutes")
            cur.execute("INSERT INTO orders(customer,created_at,status,total,dataset) VALUES(?,?,?,?,?)",
                        (random.choice(NAMES),created,status,total,"demo"))
            oid = cur.lastrowid
            for name,price,qty,mid in lines:
                cur.execute("INSERT INTO order_items(order_id,menu_item_id,item_name,quantity,unit_price,line_total,dataset) VALUES(?,?,?,?,?,?,?)",
                            (oid,mid,name,qty,price,qty*price,"demo"))
                if status == "Completed":
                    cur.execute("INSERT INTO sales(order_id,sold_at,item_name,quantity,unit_price,total,dataset) VALUES(?,?,?,?,?,?,?)",
                                (oid,created,name,qty,price,qty*price,"demo"))
    for offset in range(0,30):
        day = today - timedelta(days=offset)
        for name,cat,price,stock in random.sample(MENU, random.randint(1,2)):
            prepared = random.randint(15,55)
            sold = random.randint(8,prepared)
            wasted = prepared-sold
            if wasted:
                cur.execute("INSERT INTO wastage(wasted_on,item_name,prepared,sold,wasted,unit,reason,dataset) VALUES(?,?,?,?,?,?,?,?)",
                            (day.isoformat(),name,prepared,sold,wasted,"portions",random.choice(REASONS),"demo"))
    conn.commit()
