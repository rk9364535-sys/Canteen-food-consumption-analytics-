import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date, timedelta
from database import init_db, seed_demo, query, execute
from utils.authentication import check_login
from utils.calculations import frame, money

st.set_page_config(page_title="Canteen Food Consumption Analytics", page_icon="🍽️", layout="wide")
init_db()
seed_demo()

st.markdown("""
<style>
:root { --primary:#176b5b; --ink:#172b4d; --muted:#64748b; }
.block-container {padding-top:1.2rem; padding-bottom:2.5rem; max-width:1450px;}
[data-testid="stAppViewContainer"] {background:#f6f8fb;}
[data-testid="stHeader"] {background:rgba(255,255,255,.85);}
[data-testid="stSidebar"] {background:linear-gradient(180deg,#102f3a 0%,#174d50 100%);}
[data-testid="stSidebar"] * {color:#f4fbfa !important;}
[data-testid="stSidebar"] [data-testid="stRadio"] label {padding:8px 10px; border-radius:9px;}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {background:rgba(255,255,255,.12);}
[data-testid="stMetric"] {background:#fff; padding:18px 18px; border-radius:15px; border:1px solid #e8edf3; box-shadow:0 3px 12px rgba(15,35,55,.045);}
[data-testid="stMetricLabel"] {color:#64748b; font-weight:600;}
[data-testid="stMetricValue"] {color:#173b45; font-weight:750;}
[data-testid="stExpander"] {background:#fff; border:1px solid #e8edf3; border-radius:12px;}
.stButton>button, .stDownloadButton>button, [data-testid="stFormSubmitButton"] button {border-radius:9px; border:0; background:#176b5b; color:white; font-weight:600; padding:.55rem 1rem;}
.stButton>button:hover, .stDownloadButton>button:hover {background:#105346; color:white;}
[data-testid="stDataFrame"] {background:#fff; border-radius:12px;}
h1,h2,h3 {color:#173b45; letter-spacing:-.02em;}
small, .stCaption {color:#64748b;}
hr {border-color:#e5eaf0;}
</style>
""", unsafe_allow_html=True)

if not check_login():
    st.stop()

with st.sidebar:
    st.title("🍽️ Canteen Analytics")
    st.caption("Food sales • consumption • wastage")
    mode = st.radio("Data mode", ["Demo", "Live"], horizontal=True, help="Demo and Live records are stored separately.")
    dataset = mode.lower()
    st.divider()
    page = st.radio("Navigation", ["Dashboard","Menu Management","Sales Management","Customer Orders",
                                  "Food Consumption","Food Wastage","Analytics & Reports","Data Management","Settings","About Project"])
    st.divider()
    st.caption(f"Current mode: {mode}")
    if st.button("Log out", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()

def records(table, extra="", params=()):
    return frame(f"SELECT * FROM {table} WHERE dataset=? {extra}", (dataset,)+tuple(params))

def date_filter():
    c1,c2 = st.columns(2)
    start = c1.date_input("From", date.today()-timedelta(days=29), key=f"{page}_from")
    end = c2.date_input("To", date.today(), key=f"{page}_to")
    return start.isoformat(), end.isoformat()

def refresh():
    st.rerun()

if page == "Dashboard":
    st.title("🍽️ Canteen Dashboard")
    st.caption(f"Welcome to your canteen analytics workspace · {mode} data")
    start,end = date_filter()
    sales = records("sales", "AND date(sold_at) BETWEEN ? AND ?", (start,end))
    orders = records("orders", "AND date(created_at) BETWEEN ? AND ? AND status='Completed'", (start,end))
    menu = records("menu_items")
    waste = records("wastage", "AND wasted_on BETWEEN ? AND ?", (start,end))
    revenue = sales["total"].sum() if not sales.empty else 0
    qty = sales["quantity"].sum() if not sales.empty else 0
    total_waste = waste["wasted"].sum() if not waste.empty else 0
    avg = revenue/len(orders) if len(orders) else 0
    m1,m2,m3 = st.columns(3)
    m1.metric("Total Sales", money(revenue))
    m2.metric("Completed Orders", f"{len(orders):,}")
    m3.metric("Menu Items", f"{len(menu):,}")
    m4,m5,m6 = st.columns(3)
    m4.metric("Quantity Sold", f"{int(qty):,}")
    m5.metric("Food Wasted", f"{total_waste:,.1f} portions")
    m6.metric("Average Order Value", money(avg))
    st.divider()
    left,right = st.columns(2)
    with left:
        st.subheader("Daily Sales Overview")
        if not sales.empty:
            sales["date"] = pd.to_datetime(sales["sold_at"]).dt.date.astype(str)
            daily = sales.groupby("date",as_index=False)["total"].sum()
            st.line_chart(daily.set_index("date"))
        else: st.info("No sales for this date range.")
    with right:
        st.subheader("Top Food Items")
        if not sales.empty:
            top = sales.groupby("item_name",as_index=False)["quantity"].sum().sort_values("quantity",ascending=False).head(5)
            st.bar_chart(top.set_index("item_name"))
        else: st.info("No sales data available.")
    left,right = st.columns(2)
    with left:
        st.subheader("Category-wise Revenue")
        if not sales.empty:
            menu_map = records("menu_items")[["name","category"]].drop_duplicates()
            cat = sales.merge(menu_map,left_on="item_name",right_on="name",how="left").groupby("category",dropna=False)["total"].sum()
            st.plotly_chart(px.pie(values=cat.values,names=cat.index,title="Revenue by category",hole=0.48),use_container_width=True)
        else: st.info("No category sales data.")
    with right:
        st.subheader("Recent Orders")
        recent = records("orders","ORDER BY created_at DESC LIMIT 8")
        if not recent.empty: st.dataframe(recent[["id","customer","created_at","status","total"]],use_container_width=True,hide_index=True)
        else: st.info("No orders yet.")

elif page == "Menu Management":
    st.title("🍱 Menu Management")
    st.caption("Add, update and organize the food items available in your canteen.")
    with st.expander("➕ Add food item",expanded=False):
        with st.form("add_menu"):
            a,b,c = st.columns(3)
            name = a.text_input("Food name")
            category = b.selectbox("Category",["Breakfast","Lunch","Snacks","Beverages","Dinner"])
            price = c.number_input("Price (₹)",min_value=0.0,step=5.0)
            stock = a.number_input("Available stock",min_value=0,step=1)
            desc = b.text_input("Description")
            available = c.checkbox("Available",value=True)
            if st.form_submit_button("Add item"):
                if name.strip():
                    execute("INSERT INTO menu_items(name,category,price,stock,description,available,dataset) VALUES(?,?,?,?,?,?,?)",
                            (name.strip(),category,price,int(stock),desc,int(available),dataset))
                    st.success("Food item added."); refresh()
                else: st.error("Enter a food name.")
    df = records("menu_items")
    st.subheader("Current menu")
    if df.empty: st.info("No menu items.")
    else:
        st.dataframe(df.drop(columns=["dataset"]),use_container_width=True,hide_index=True)
        ids = df["id"].tolist()
        chosen = st.selectbox("Select item to edit or delete",ids,format_func=lambda x: f"#{x} — {df.loc[df.id==x,'name'].iloc[0]}")
        item = df[df.id==chosen].iloc[0]
        with st.form("edit_menu"):
            a,b,c = st.columns(3)
            en = a.text_input("Name",item["name"])
            ec = b.text_input("Category",item["category"])
            ep = c.number_input("Price (₹)",min_value=0.0,value=float(item["price"]))
            es = a.number_input("Stock",min_value=0,value=int(item["stock"]))
            ed = b.text_input("Description",item["description"] or "")
            ea = c.checkbox("Available",value=bool(item["available"]))
            x,y = st.columns(2)
            save = x.form_submit_button("Save changes")
            delete = y.form_submit_button("Delete item")
            if save:
                execute("UPDATE menu_items SET name=?,category=?,price=?,stock=?,description=?,available=? WHERE id=? AND dataset=?",
                        (en,ec,ep,int(es),ed,int(ea),chosen,dataset)); st.success("Updated."); refresh()
            if delete:
                execute("DELETE FROM menu_items WHERE id=? AND dataset=?",(chosen,dataset)); st.warning("Item deleted. Historical order item snapshots are retained."); refresh()

elif page == "Customer Orders":
    st.title("🧾 Customer Orders")
    st.caption("Create customer orders and track their preparation status.")
    menu = records("menu_items","AND available=1")
    with st.expander("➕ Create customer order",expanded=True):
        if menu.empty: st.warning("Add available menu items first.")
        else:
            with st.form("new_order"):
                customer = st.text_input("Customer name", "Walk-in")
                chosen_items = st.multiselect("Food items",menu["name"].tolist())
                selections = {}
                cols = st.columns(3)
                for i,n in enumerate(chosen_items):
                    selections[n] = cols[i%3].number_input(f"{n} quantity",min_value=1,value=1,key=f"qty_{n}")
                status = st.selectbox("Order status",["Pending","Preparing","Completed","Cancelled"])
                if st.form_submit_button("Create order"):
                    if not chosen_items: st.error("Choose at least one item.")
                    else:
                        total = sum(float(menu.loc[menu.name==n,"price"].iloc[0])*q for n,q in selections.items())
                        with __import__("database").get_conn() as conn:
                            cur=conn.cursor()
                            cur.execute("INSERT INTO orders(customer,created_at,status,total,dataset) VALUES(?,?,?,?,?)",
                                        (customer or "Walk-in",__import__("datetime").datetime.now().isoformat(timespec="minutes"),status,total,dataset))
                            oid=cur.lastrowid
                            for n,q in selections.items():
                                row=menu[menu.name==n].iloc[0]; price=float(row.price)
                                cur.execute("INSERT INTO order_items(order_id,menu_item_id,item_name,quantity,unit_price,line_total,dataset) VALUES(?,?,?,?,?,?,?)",
                                            (oid,int(row.id),n,int(q),price,price*q,dataset))
                                if status=="Completed":
                                    cur.execute("INSERT INTO sales(order_id,sold_at,item_name,quantity,unit_price,total,dataset) VALUES(?,?,?,?,?,?,?)",
                                                (oid,__import__("datetime").datetime.now().isoformat(timespec="minutes"),n,int(q),price,price*q,dataset))
                            conn.commit()
                        st.success(f"Order #{oid} created."); refresh()
    orders = records("orders","ORDER BY created_at DESC")
    st.subheader("Order history")
    if not orders.empty:
        st.dataframe(orders.drop(columns=["dataset"]),use_container_width=True,hide_index=True)
        oid = st.selectbox("Select order to update",orders.id.tolist(),format_func=lambda x:f"Order #{x}")
        new_status = st.selectbox("Update status",["Pending","Preparing","Completed","Cancelled"],key="status_update")
        if st.button("Update order status"):
            old = orders[orders.id==oid].iloc[0]["status"]
            if old != "Completed" and new_status == "Completed":
                items=frame("SELECT * FROM order_items WHERE order_id=? AND dataset=?",(int(oid),dataset))
                with __import__("database").get_conn() as conn:
                    for _,r in items.iterrows():
                        conn.execute("INSERT INTO sales(order_id,sold_at,item_name,quantity,unit_price,total,dataset) VALUES(?,?,?,?,?,?,?)",
                                     (int(oid),__import__("datetime").datetime.now().isoformat(timespec="minutes"),r.item_name,int(r.quantity),float(r.unit_price),float(r.line_total),dataset))
                    conn.execute("UPDATE orders SET status=? WHERE id=? AND dataset=?",(new_status,int(oid),dataset)); conn.commit()
            else:
                execute("UPDATE orders SET status=? WHERE id=? AND dataset=?",(new_status,int(oid),dataset))
                if new_status=="Cancelled" and old=="Completed":
                    execute("DELETE FROM sales WHERE order_id=? AND dataset=?",(int(oid),dataset))
            st.success("Order status updated."); refresh()
        details = frame("SELECT item_name,quantity,unit_price,line_total FROM order_items WHERE order_id=? AND dataset=?",(int(oid),dataset))
        st.caption("Selected order items"); st.dataframe(details,use_container_width=True,hide_index=True)
    else: st.info("No orders in this mode.")

elif page == "Sales Management":
    st.title("💰 Sales Management")
    st.caption("Record and review canteen sales.")
    with st.expander("➕ Add manual sale"):
        menu=records("menu_items")
        with st.form("manual_sale"):
            names=menu.name.tolist() if not menu.empty else []
            item=st.selectbox("Food item",names)
            qty=st.number_input("Quantity",min_value=1,value=1)
            price=float(menu.loc[menu.name==item,"price"].iloc[0]) if names else 0
            sale_date=st.date_input("Sale date",date.today())
            if st.form_submit_button("Add sale") and names:
                execute("INSERT INTO sales(order_id,sold_at,item_name,quantity,unit_price,total,dataset) VALUES(NULL,?,?,?,?,?,?)",
                        (sale_date.isoformat(),item,int(qty),price,int(qty)*price,dataset)); st.success("Sale added."); refresh()
    df=records("sales","ORDER BY sold_at DESC")
    st.dataframe(df.drop(columns=["dataset"]) if not df.empty else df,use_container_width=True,hide_index=True)
    if not df.empty:
        sid=st.selectbox("Select sale ID to delete",df.id.tolist())
        if st.button("Delete selected sale"):
            execute("DELETE FROM sales WHERE id=? AND dataset=?",(int(sid),dataset)); refresh()

elif page == "Food Consumption":
    st.title("🥗 Food Consumption")
    st.caption("Understand which foods are consumed most often.")
    start,end=date_filter()
    df=records("sales","AND date(sold_at) BETWEEN ? AND ?",(start,end))
    if df.empty: st.info("No consumption data for selected dates.")
    else:
        a,b=st.columns(2)
        top=df.groupby("item_name",as_index=False)["quantity"].sum().sort_values("quantity",ascending=False)
        a.subheader("Most consumed items"); a.bar_chart(top.set_index("item_name"))
        daily=df.assign(day=pd.to_datetime(df.sold_at).dt.date.astype(str)).groupby("day",as_index=False)["quantity"].sum()
        b.subheader("Daily consumption"); b.line_chart(daily.set_index("day"))
        st.subheader("Consumption summary")
        st.dataframe(top,use_container_width=True,hide_index=True)
        st.metric("Total quantity consumed",int(df.quantity.sum()))

elif page == "Food Wastage":
    st.title("♻️ Food Wastage")
    st.caption("Track prepared, sold and wasted food quantities.")
    menu=records("menu_items")
    with st.expander("➕ Add wastage record",expanded=True):
        names=menu.name.tolist() if not menu.empty else ["Other"]
        with st.form("waste_form"):
            a,b,c=st.columns(3)
            day=a.date_input("Date",date.today())
            item=b.selectbox("Food item",names)
            prepared=c.number_input("Prepared quantity",min_value=0.0,value=20.0)
            sold=a.number_input("Sold quantity",min_value=0.0,value=15.0)
            unit=b.selectbox("Unit",["portions","kg","pieces"])
            reason=c.selectbox("Reason",["Excess preparation","Low customer demand","Unsold leftover food","Food expiry","Other"])
            if st.form_submit_button("Save wastage"):
                if sold>prepared: st.error("Sold quantity cannot exceed prepared quantity.")
                else:
                    execute("INSERT INTO wastage(wasted_on,item_name,prepared,sold,wasted,unit,reason,dataset) VALUES(?,?,?,?,?,?,?,?)",
                            (day.isoformat(),item,prepared,sold,prepared-sold,unit,reason,dataset)); refresh()
    df=records("wastage","ORDER BY wasted_on DESC")
    if not df.empty:
        st.metric("Total recorded wastage",f"{df.wasted.sum():,.1f} {df.unit.iloc[0]}")
        st.dataframe(df.drop(columns=["dataset"]),use_container_width=True,hide_index=True)
        wid=st.selectbox("Select wastage record to delete",df.id.tolist())
        if st.button("Delete selected wastage"): execute("DELETE FROM wastage WHERE id=? AND dataset=?",(int(wid),dataset)); refresh()
        st.subheader("Wastage by food item")
        st.bar_chart(df.groupby("item_name")["wasted"].sum())
    else: st.info("No wastage records yet.")

elif page == "Analytics & Reports":
    st.title("📊 Analytics & Reports")
    st.caption("Explore trends and download reports for your selected period.")
    start,end=date_filter()
    sales=records("sales","AND date(sold_at) BETWEEN ? AND ?",(start,end))
    if sales.empty: st.info("No sales available for this period.")
    else:
        sales["day"]=pd.to_datetime(sales.sold_at).dt.date.astype(str)
        daily=sales.groupby("day",as_index=False).total.sum()
        st.subheader("Revenue trend"); st.line_chart(daily.set_index("day"))
        top=sales.groupby("item_name",as_index=False).agg(revenue=("total","sum"),quantity=("quantity","sum")).sort_values("revenue",ascending=False)
        a,b=st.columns(2)
        a.subheader("Top revenue items"); a.bar_chart(top.set_index("item_name")["revenue"])
        b.subheader("Least-selling items"); st.dataframe(top.sort_values("quantity").head(5),use_container_width=True,hide_index=True)
        st.subheader("Automatically generated insights")
        st.success(f"Top-selling item by quantity: {top.sort_values('quantity',ascending=False).iloc[0].item_name}")
        st.info(f"Highest revenue item: {top.iloc[0].item_name} ({money(top.iloc[0].revenue)})")
        st.metric("Average daily revenue",money(daily.total.mean()))
        st.download_button("Download sales report CSV",sales.to_csv(index=False).encode("utf-8"),"sales_report.csv","text/csv")

elif page == "Data Management":
    st.title("Data Management")
    st.warning(f"You are managing **{mode}** records. Demo and Live records are separate.")
    st.subheader("Export data")
    for table,label in [("menu_items","Menu"),("orders","Orders"),("sales","Sales"),("wastage","Wastage")]:
        df=records(table)
        st.download_button(f"Download {label} CSV",df.to_csv(index=False).encode("utf-8"),f"{dataset}_{table}.csv","text/csv",key=f"dl_{table}")
    st.divider()
    st.subheader("Restore demo data")
    st.caption("This replaces only the demo dataset and does not alter live records.")
    confirm=st.checkbox("I understand that existing demo records will be replaced.")
    if st.button("Restore Demo Data",disabled=not confirm):
        from database import restore_demo
        restore_demo(); st.success("Demo records restored."); refresh()
    st.subheader("Import menu CSV")
    uploaded=st.file_uploader("Upload CSV with columns: name, category, price, stock",type=["csv"])
    if uploaded and st.button("Import menu"):
        try:
            data=pd.read_csv(uploaded)
            required={"name","category","price","stock"}
            if not required.issubset(data.columns): st.error("CSV is missing required columns.")
            else:
                for _,r in data.iterrows():
                    execute("INSERT INTO menu_items(name,category,price,stock,dataset) VALUES(?,?,?,?,?)",
                            (str(r["name"]),str(r["category"]),float(r["price"]),int(r["stock"]),dataset))
                st.success(f"Imported {len(data)} menu items."); refresh()
        except Exception as e: st.error(f"Import failed: {e}")

elif page == "Settings":
    st.title("Settings")
    st.text_input("Canteen name",value="My College Canteen",key="canteen_name")
    st.number_input("Wastage alert threshold (%)",min_value=1,max_value=100,value=20)
    st.selectbox("Currency",["INR (₹)"])
    st.info("For cloud deployment with persistent data, configure Supabase PostgreSQL. Local SQLite is suitable for local lab demonstrations.")

elif page == "About Project":
    st.title("About Project")
    st.markdown("""
    **Canteen Food Consumption Analytics** is a Python-based data analytics application.

    **Objectives**
    - Analyze daily food sales and customer orders.
    - Identify popular and low-demand food items.
    - Understand food consumption patterns.
    - Monitor food wastage and support better preparation planning.

    **Technology used:** Python, Streamlit, SQLite, Pandas, NumPy and Plotly.

    **Academic domain:** Python Programming Lab / Data Analytics.
    """)
