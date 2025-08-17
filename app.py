# app.py - Streamlit UI for Local Food Wastage Management System
import os
import sqlite3
import pandas as pd
import streamlit as st
from datetime import datetime, date

DB_PATH = os.environ.get("DB_PATH", "food.db")

st.set_page_config(page_title="Local Food Wastage Management", layout="wide")

# ---------------- DB helpers ----------------
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def run_query(query, params=None):
    conn = get_conn()
    df = pd.read_sql_query(query, conn, params=params or {})
    conn.close()
    return df

def execute(query, params=None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(query, params or [])
    conn.commit()
    conn.close()

def execute_many(query, params_list):
    conn = get_conn()
    cur = conn.cursor()
    cur.executemany(query, params_list)
    conn.commit()
    conn.close()

# --------------- UI Layout ---------------
st.title("Local Food Wastage Management System")
st.caption("Connect surplus food providers with receivers, reduce waste, and analyze trends.")

tab_dashboard, tab_crud, tab_analysis = st.tabs(["🏠 Dashboard", "🛠️ CRUD", "📊 Analysis"])

# --------------- Dashboard ---------------
with tab_dashboard:
    st.subheader("Filters")
    cities = run_query("SELECT DISTINCT City FROM Providers WHERE City IS NOT NULL UNION SELECT DISTINCT Location FROM Food_Listings WHERE Location IS NOT NULL ORDER BY City").City.dropna().tolist()
    providers = run_query("SELECT Provider_ID, Name FROM Providers ORDER BY Name")
    food_types = run_query("SELECT DISTINCT Food_Type FROM Food_Listings WHERE Food_Type IS NOT NULL ORDER BY Food_Type").Food_Type.dropna().tolist()
    meal_types = run_query("SELECT DISTINCT Meal_Type FROM Food_Listings WHERE Meal_Type IS NOT NULL ORDER BY Meal_Type").Meal_Type.dropna().tolist()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        city_filter = st.selectbox("City", options=["All"] + cities)
    with col2:
        provider_filter = st.selectbox("Provider", options=["All"] + providers["Name"].tolist())
    with col3:
        food_type_filter = st.selectbox("Food Type", options=["All"] + food_types)
    with col4:
        meal_type_filter = st.selectbox("Meal Type", options=["All"] + meal_types)

    base_query = "SELECT f.Food_ID, f.Food_Name, f.Quantity, f.Expiry_Date, p.Name as Provider, f.Location, f.Food_Type, f.Meal_Type, p.Contact FROM Food_Listings f JOIN Providers p ON p.Provider_ID = f.Provider_ID WHERE 1=1"
    params = {}
    if city_filter != "All":
        base_query += " AND f.Location = :city"
        params["city"] = city_filter
    if provider_filter != "All":
        base_query += " AND p.Name = :pname"
        params["pname"] = provider_filter
    if food_type_filter != "All":
        base_query += " AND f.Food_Type = :ft"
        params["ft"] = food_type_filter
    if meal_type_filter != "All":
        base_query += " AND f.Meal_Type = :mt"
        params["mt"] = meal_type_filter

    listings = run_query(base_query + " ORDER BY datetime(f.Expiry_Date) ASC", params)
    st.markdown("### Available Food Listings")
    st.dataframe(listings, use_container_width=True)

    # Simple KPIs
    colk1, colk2, colk3, colk4 = st.columns(4)
    with colk1:
        total_providers = int(run_query("SELECT COUNT(*) as c FROM Providers")["c"][0])
        st.metric("Providers", total_providers)
    with colk2:
        total_receivers = int(run_query("SELECT COUNT(*) as c FROM Receivers")["c"][0])
        st.metric("Receivers", total_receivers)
    with colk3:
        total_listings = int(run_query("SELECT COUNT(*) as c FROM Food_Listings")["c"][0])
        st.metric("Food Listings", total_listings)
    with colk4:
        total_claims = int(run_query("SELECT COUNT(*) as c FROM Claims")["c"][0])
        st.metric("Claims", total_claims)

    st.markdown("#### Listings by City")
    by_city = run_query("SELECT Location as City, COUNT(*) as Listings FROM Food_Listings GROUP BY Location ORDER BY Listings DESC")
    if len(by_city):
        by_city_chart = by_city.set_index("City")
        st.bar_chart(by_city_chart)

# --------------- CRUD ---------------
with tab_crud:
    st.subheader("Create / Read / Update / Delete")
    crud_tab1, crud_tab2, crud_tab3, crud_tab4 = st.tabs(["Providers","Receivers","Food Listings","Claims"])

    # Providers
    with crud_tab1:
        st.markdown("##### Add Provider")
        with st.form("add_provider"):
            pid = st.number_input("Provider_ID", step=1, min_value=1)
            pname = st.text_input("Name")
            ptype = st.selectbox("Type", ["Restaurant","Grocery Store","Supermarket","Household","Other"])
            paddr = st.text_input("Address")
            pcity = st.text_input("City")
            pcontact = st.text_input("Contact")
            submitted = st.form_submit_button("Add")
            if submitted:
                execute("INSERT INTO Providers(Provider_ID,Name,Type,Address,City,Contact) VALUES(?,?,?,?,?,?)",
                        [pid,pname,ptype,paddr,pcity,pcontact])
                st.success("Provider added.")

        st.markdown("##### Edit/Delete Provider")
        dfp = run_query("SELECT * FROM Providers ORDER BY Provider_ID")
        st.dataframe(dfp, use_container_width=True)
        colA, colB = st.columns(2)
        with colA:
            edit_id = st.number_input("Provider_ID to Edit", step=1, min_value=1, value=1)
            new_city = st.text_input("New City")
            if st.button("Update City"):
                execute("UPDATE Providers SET City=? WHERE Provider_ID=?", [new_city, edit_id])
                st.success("Updated.")
        with colB:
            del_id = st.number_input("Provider_ID to Delete", step=1, min_value=1, value=1, key="delp")
            if st.button("Delete Provider"):
                execute("DELETE FROM Providers WHERE Provider_ID=?", [del_id])
                st.warning("Deleted (and dependent listings/claims if any).")

    # Receivers
    with crud_tab2:
        st.markdown("##### Add Receiver")
        with st.form("add_receiver"):
            rid = st.number_input("Receiver_ID", step=1, min_value=1)
            rname = st.text_input("Name", key="rname")
            rtype = st.selectbox("Type", ["NGO","Community Center","Individual","Other"])
            rcity = st.text_input("City", key="rcity")
            rcontact = st.text_input("Contact", key="rcontact")
            submitted = st.form_submit_button("Add")
            if submitted:
                execute("INSERT INTO Receivers(Receiver_ID,Name,Type,City,Contact) VALUES(?,?,?,?,?)",
                        [rid,rname,rtype,rcity,rcontact])
                st.success("Receiver added.")

        st.markdown("##### Edit/Delete Receiver")
        dfr = run_query("SELECT * FROM Receivers ORDER BY Receiver_ID")
        st.dataframe(dfr, use_container_width=True)
        colA, colB = st.columns(2)
        with colA:
            edit_id = st.number_input("Receiver_ID to Edit", step=1, min_value=1, value=1, key="erid")
            new_contact = st.text_input("New Contact", key="newrc")
            if st.button("Update Contact"):
                execute("UPDATE Receivers SET Contact=? WHERE Receiver_ID=?", [new_contact, edit_id])
                st.success("Updated.")
        with colB:
            del_id = st.number_input("Receiver_ID to Delete", step=1, min_value=1, value=1, key="delr")
            if st.button("Delete Receiver"):
                execute("DELETE FROM Receivers WHERE Receiver_ID=?", [del_id])
                st.warning("Deleted.")

    # Food Listings
    with crud_tab3:
        st.markdown("##### Add Food Listing")
        provider_opts = run_query("SELECT Provider_ID, Name FROM Providers ORDER BY Name")
        with st.form("add_food"):
            fid = st.number_input("Food_ID", step=1, min_value=1)
            fname = st.text_input("Food Name")
            qty = st.number_input("Quantity", step=1, min_value=0, value=0)
            exp = st.date_input("Expiry Date", value=date.today())
            pid = st.selectbox("Provider", options=provider_opts["Provider_ID"].tolist(), format_func=lambda x: provider_opts.set_index("Provider_ID").loc[x,"Name"] if x in provider_opts["Provider_ID"].tolist() else str(x))
            ptype = st.text_input("Provider Type")
            loc = st.text_input("Location")
            ftype = st.selectbox("Food Type", ["Vegetarian","Non-Vegetarian","Vegan","Other"])
            mtype = st.selectbox("Meal Type", ["Breakfast","Lunch","Dinner","Snacks","Other"])
            submitted = st.form_submit_button("Add")
            if submitted:
                execute("INSERT INTO Food_Listings(Food_ID,Food_Name,Quantity,Expiry_Date,Provider_ID,Provider_Type,Location,Food_Type,Meal_Type) VALUES(?,?,?,?,?,?,?,?,?)",
                        [fid,fname,int(qty),str(exp),pid,ptype,loc,ftype,mtype])
                st.success("Food listing added.")

        st.markdown("##### Edit/Delete Food Listing")
        dff = run_query("SELECT * FROM Food_Listings ORDER BY datetime(Expiry_Date) ASC")
        st.dataframe(dff, use_container_width=True)
        colA, colB = st.columns(2)
        with colA:
            edit_id = st.number_input("Food_ID to Edit", step=1, min_value=1, value=1, key="efid")
            new_qty = st.number_input("New Quantity", step=1, min_value=0, key="nqty")
            if st.button("Update Quantity"):
                execute("UPDATE Food_Listings SET Quantity=? WHERE Food_ID=?", [int(new_qty), edit_id])
                st.success("Updated.")
        with colB:
            del_id = st.number_input("Food_ID to Delete", step=1, min_value=1, value=1, key="delf")
            if st.button("Delete Food Listing"):
                execute("DELETE FROM Food_Listings WHERE Food_ID=?", [del_id])
                st.warning("Deleted.")

    # Claims
    with crud_tab4:
        st.markdown("##### Add Claim")
        food_opts = run_query("SELECT Food_ID, Food_Name FROM Food_Listings ORDER BY datetime(Expiry_Date) ASC")
        recv_opts = run_query("SELECT Receiver_ID, Name FROM Receivers ORDER BY Name")
        with st.form("add_claim"):
            cid = st.number_input("Claim_ID", step=1, min_value=1)
            food_id = st.selectbox("Food", options=food_opts["Food_ID"].tolist(), format_func=lambda x: food_opts.set_index("Food_ID").loc[x,"Food_Name"] if x in food_opts["Food_ID"].tolist() else str(x))
            rid = st.selectbox("Receiver", options=recv_opts["Receiver_ID"].tolist(), format_func=lambda x: recv_opts.set_index("Receiver_ID").loc[x,"Name"] if x in recv_opts["Receiver_ID"].tolist() else str(x))
            status = st.selectbox("Status", ["Pending","Completed","Cancelled"])
            ts = st.text_input("Timestamp (YYYY-MM-DD HH:MM:SS) or leave blank for now")
            submitted = st.form_submit_button("Add")
            if submitted:
                if ts.strip() == "":
                    execute("INSERT INTO Claims(Claim_ID,Food_ID,Receiver_ID,Status) VALUES(?,?,?,?)",
                            [cid,food_id,rid,status])
                else:
                    execute("INSERT INTO Claims(Claim_ID,Food_ID,Receiver_ID,Status,Timestamp) VALUES(?,?,?,?,?)",
                            [cid,food_id,rid,status,ts])
                st.success("Claim added.")

        st.markdown("##### Edit/Delete Claim")
        dfc = run_query("SELECT * FROM Claims ORDER BY datetime(Timestamp) DESC")
        st.dataframe(dfc, use_container_width=True)
        colA, colB = st.columns(2)
        with colA:
            edit_id = st.number_input("Claim_ID to Edit", step=1, min_value=1, value=1, key="ecid")
            new_status = st.selectbox("New Status", ["Pending","Completed","Cancelled"], key="ns")
            if st.button("Update Status"):
                execute("UPDATE Claims SET Status=? WHERE Claim_ID=?", [new_status, edit_id])
                st.success("Updated.")
        with colB:
            del_id = st.number_input("Claim_ID to Delete", step=1, min_value=1, value=1, key="delc")
            if st.button("Delete Claim"):
                execute("DELETE FROM Claims WHERE Claim_ID=?", [del_id])
                st.warning("Deleted.")

# --------------- Analysis ---------------
with tab_analysis:
    st.subheader("Run Built-in Analyses (15+ SQL queries)")
    st.caption("These mirror the project's required questions.")

    qmap = {
        "Providers per city": "SELECT City, COUNT(*) AS provider_count FROM Providers GROUP BY City ORDER BY provider_count DESC;",
        "Receivers per city": "SELECT City, COUNT(*) AS receiver_count FROM Receivers GROUP BY City ORDER BY receiver_count DESC;",
        "Top contributing provider type": "SELECT Provider_Type, COUNT(*) AS listings_count FROM Food_Listings GROUP BY Provider_Type ORDER BY listings_count DESC;",
        "Provider contacts by city": "SELECT Name, Type, Address, Contact FROM Providers WHERE City = :city ORDER BY Name;",
        "Receivers with most claims": "SELECT r.Receiver_ID, r.Name, COUNT(*) AS total_claims FROM Claims c JOIN Receivers r ON r.Receiver_ID = c.Receiver_ID GROUP BY r.Receiver_ID, r.Name ORDER BY total_claims DESC;",
        "Total quantity available": "SELECT SUM(Quantity) AS total_quantity_available FROM Food_Listings;",
        "City with highest listings": "SELECT Location AS City, COUNT(*) AS listings_count FROM Food_Listings GROUP BY Location ORDER BY listings_count DESC;",
        "Most common food types": "SELECT Food_Type, COUNT(*) AS availability_count FROM Food_Listings GROUP BY Food_Type ORDER BY availability_count DESC;",
        "Claims per food item": "SELECT f.Food_ID, f.Food_Name, COUNT(c.Claim_ID) AS claims_count FROM Food_Listings f LEFT JOIN Claims c ON c.Food_ID = f.Food_ID GROUP BY f.Food_ID, f.Food_Name ORDER BY claims_count DESC;",
        "Provider with most successful claims": "SELECT p.Provider_ID, p.Name, COUNT(*) AS successful_claims FROM Claims c JOIN Food_Listings f ON f.Food_ID = c.Food_ID JOIN Providers p ON p.Provider_ID = f.Provider_ID WHERE c.Status = 'Completed' GROUP BY p.Provider_ID, p.Name ORDER BY successful_claims DESC;",
        "Claims status %": "SELECT Status, ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM Claims), 2) AS pct FROM Claims GROUP BY Status;",
        "Avg quantity claimed per receiver": "SELECT r.Receiver_ID, r.Name, ROUND(AVG(CASE WHEN c.Status='Completed' THEN f.Quantity END),2) AS avg_quantity_completed_claims FROM Receivers r LEFT JOIN Claims c ON c.Receiver_ID = r.Receiver_ID LEFT JOIN Food_Listings f ON f.Food_ID = c.Food_ID GROUP BY r.Receiver_ID, r.Name ORDER BY avg_quantity_completed_claims DESC;",
        "Most claimed meal type": "SELECT f.Meal_Type, COUNT(*) AS claims_count FROM Claims c JOIN Food_Listings f ON f.Food_ID = c.Food_ID GROUP BY f.Meal_Type ORDER BY claims_count DESC;",
        "Total donated by provider": "SELECT p.Provider_ID, p.Name, SUM(f.Quantity) AS total_quantity_donated FROM Providers p LEFT JOIN Food_Listings f ON f.Provider_ID = p.Provider_ID GROUP BY p.Provider_ID, p.Name ORDER BY total_quantity_donated DESC;",
        "Expiring in next 2 days": "SELECT * FROM Food_Listings WHERE DATE(Expiry_Date) <= DATE('now','+2 day') ORDER BY Expiry_Date;",
        "City conversion rate": """WITH listings AS (
  SELECT Location AS City, COUNT(*) AS total_listings FROM Food_Listings GROUP BY Location
),
completed AS (
  SELECT f.Location AS City, COUNT(*) AS completed_claims
  FROM Claims c JOIN Food_Listings f ON f.Food_ID = c.Food_ID
  WHERE c.Status='Completed' GROUP BY f.Location
)
SELECT l.City, COALESCE(c.completed_claims,0) AS completed_claims, l.total_listings,
       ROUND(100.0 * COALESCE(c.completed_claims,0) / NULLIF(l.total_listings,0),2) AS conversion_rate_pct
FROM listings l LEFT JOIN completed c ON c.City = l.City
ORDER BY conversion_rate_pct DESC;"""
    }

    selected = st.selectbox("Select a query", list(qmap.keys()))
    params = {}
    if selected == "Provider contacts by city":
        city = st.text_input("City", value="")
        params[":city"] = city

    # Convert :param to sqlite3 named style
    sql = qmap[selected].replace(":city", ":city")
    df = run_query(sql, params if params else None)
    st.dataframe(df, use_container_width=True)

    # Simple chart when applicable
    if selected in ["Providers per city","Receivers per city","City with highest listings","Most common food types"] and not df.empty:
        first_col = df.columns[0]
        st.bar_chart(df.set_index(first_col))

