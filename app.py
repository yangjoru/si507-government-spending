"""Streamlit interface. Run: streamlit run app.py"""
import pandas as pd
import streamlit as st
from spending import SpendingDatabase, FUNCTIONS, TOTAL, AGGREGATES
from ppp import PPPIndex

st.set_page_config(page_title="Public Spending Explorer", page_icon="🌐", layout="wide")

@st.cache_resource
def load_database():
    return SpendingDatabase.load()

@st.cache_resource
def load_ppp():
    return PPPIndex.load()

db = load_database()
ppp = load_ppp()
countries = db.countries()
all_areas = db.countries(include_aggregates=True)
years = sorted({year for c in countries for year in db.years(c)})
default_year = 2024 if 2024 in years else years[-1]

def area(code):
    return db.names[code]

def year_select(options, label="Year"):
    return st.selectbox(label, options, index=options.index(default_year) if default_year in options else len(options)-1)

def function_select():
    return st.selectbox("Policy area", list(FUNCTIONS), format_func=FUNCTIONS.get, index=6)

def single_area():
    return st.selectbox("Country or region", all_areas, format_func=area,
                        index=all_areas.index("DEU"))

def label_sources(countries, year):
    return ", ".join(f"{area(c)}: {db.source(c, year) or 'unavailable'}" for c in countries)

def source_note(c, year):
    total = db.get(c, year, TOTAL)
    if total:
        st.caption(f"Source: {total.source} · {year} · Million {total.currency}. "
                   f"Source status: {total.status or 'unflagged'}.")
    if c == "USA":
        st.info("US environmental protection is reported as zero in this extract for some years; "
                "this does not establish that no environmental spending occurred.")

st.title("Where does public money go?")
st.caption("Explore general government expenditure across countries and years, using COFOG.")
a,b,c = st.columns(3)
a.metric("Countries", len(countries))
b.metric("Regional aggregates", len(all_areas)-len(countries))
c.metric("Selected observations", f"{len(db.observations()):,}")
mode = st.sidebar.radio("Explore", ["Spending Breakdown", "Country Comparison",
                                   "Historical Trends", "Country Ranking", "Subcategory Explorer"])
measurement = st.sidebar.radio("Measurement", ["Share of expenditure (%)", "PPP-adjusted USD per capita"])
use_ppp = measurement == "PPP-adjusted USD per capita"
value_column = "PPP-adjusted USD/person" if use_ppp else "Share (%)"
st.sidebar.caption("Source hierarchy: OECD first, Eurostat fallback.")
if use_ppp:
    st.caption("Current international dollars per person, using GDP purchasing power parity and total population. Missing inputs or mismatched currencies are unavailable, not zero. GDP PPP is not a sector-specific price adjustment; historical values are not constant-price measures.")

def metric_value(c, y, k):
    return ppp.per_capita(db, c, y, k) if use_ppp else db.share(c, y, k)

def display_value(v):
    if v is None:
        return "Unavailable"
    return f"${v:,.0f}" if use_ppp else f"{v:.2f}%"

def chart_rows(df, label, column):
    if column in df and df[column].notna().any():
        st.bar_chart(df.dropna(subset=[column]).set_index(label)[column], horizontal=True)
    else:
        st.info("No data for this measurement and selection.")

st.header(mode)

if mode == "Spending Breakdown":
    c = single_area()
    y = year_select(db.years(c))
    total = db.get(c, y, TOTAL)
    st.metric("Total government expenditure", f"{total.amount:,.0f} million {total.currency}")
    if use_ppp:
        st.metric("Total PPP-adjusted expenditure per person", display_value(metric_value(c, y, TOTAL)))
    rows = [{"Policy area": FUNCTIONS[k], "Share (%)": v,
             f"Amount (million {total.currency})": db.get(c,y,k).amount,
             "Status": db.get(c,y,k).status or "unflagged"} for k,v in db.breakdown(c,y)]
    df = pd.DataFrame(rows)
    if use_ppp:
        df[value_column] = [metric_value(c, y, k) for k in FUNCTIONS]
    df = df.sort_values(value_column, ascending=False)
    chart_rows(df, "Policy area", value_column)
    st.dataframe(df, hide_index=True)
    source_note(c,y)

elif mode == "Country Comparison":
    chosen = st.multiselect("Countries or regions", all_areas, default=["DEU","USA","JPN"], format_func=area)
    y = year_select(years)
    k = function_select()
    df = pd.DataFrame([{"Country": area(c), value_column: metric_value(c,y,k),
                        "Source": db.source(c,y) or "Unavailable",
                        "Status": db.get(c,y,k).status if db.get(c,y,k) else "Unavailable"}
                       for c,v in db.comparison(chosen,y,k)],
                      columns=["Country",value_column,"Source","Status"])
    chart_rows(df, "Country", value_column)
    st.dataframe(df,hide_index=True)
    st.caption("Missing observations are not zero." if use_ppp else "Share of each country's own total government expenditure. Missing observations are not zero.")

elif mode == "Historical Trends":
    chosen = st.multiselect("Countries or regions", all_areas, default=["DEU","USA","JPN"],format_func=area)
    k = function_select()
    start,end = st.slider("Years", min(years), max(years), (2000,default_year))
    df = pd.DataFrame({area(c): {y: metric_value(c,y,k) for y in range(start,end+1)} for c in chosen},
                      index=range(start,end+1))
    df.index.name = "Year"
    if chosen and df.notna().any().any():
        st.caption(value_column)
        st.line_chart(df)
        st.dataframe(df)
        provenance = pd.DataFrame({area(c): {y: db.source(c,y) for y in range(start,end+1)}
                                   for c in chosen})
        with st.expander("Source by country and year"):
            st.dataframe(provenance)
    else:
        st.info("Select countries with data in this date range.")
    st.caption("Current PPP-adjusted dollars, not inflation-adjusted over time." if use_ppp else "All series show share of government total. Missing values remain blank; changes in source may affect comparability.")

elif mode == "Country Ranking":
    y = year_select(years)
    k = function_select()
    rows = [{"Rank":i,"Country": area(c),value_column:v,"Source":db.source(c,y),
             "Status":db.get(c,y,k).status or "unflagged"}
            for i,(c,v) in enumerate(ppp.ranking(db,y,k) if use_ppp else db.ranking(y,k),1)]
    df = pd.DataFrame(rows,columns=["Rank","Country",value_column,"Source","Status"])
    st.caption(f"{len(rows)} countries available out of {len(countries)}; regional aggregates excluded.")
    if rows:
        chart_rows(df, "Country", value_column)
        st.dataframe(df,hide_index=True)
    else:
        st.info("No data for this selection.")
    st.caption("Ranking measures spending per person, not performance." if use_ppp else "Ranking measures expenditure composition, not performance or spending per capita.")

else:
    c = single_area()
    y = year_select(db.years(c))
    parent = function_select()
    records = db.subcategories(c,y,parent)
    st.metric(f"{FUNCTIONS[parent]} · {value_column}", display_value(metric_value(c,y,parent)))
    if not records:
        st.info("Level 2 breakdown unavailable for this selection. Level 1 remains available.")
    else:
        currency = db.get(c,y,TOTAL).currency
        df = pd.DataFrame([{"Code":k,"Subcategory":db.tree.labels[k],
                            f"Amount (million {currency})":o.amount,"Share of parent (%)":v,
                            "Status":o.status or "unflagged"} for k,o,v in records])
        if use_ppp:
            df[value_column] = [metric_value(c,y,k) for k,_,_ in records]
        chart_rows(df, "Subcategory", value_column if use_ppp else "Share of parent (%)")
        st.dataframe(df,hide_index=True)
        expected = len(db.tree.children[parent])
        st.caption(f"{len(records)} / {expected} known subcategories reported. "
                   "A partial breakdown need not add to 100%; rounding and signed amounts can affect shares.")
    source_note(c,y)

with st.sidebar.expander("Data coverage and limitations"):
    st.write(db.audit)
    st.caption("PPP and population coverage: OECD historical population, annual GDP PPP; regions excluded from PPP. Source-specific flags are preserved. Recent values may be provisional. "
               "COFOG classifications can differ in implementation; shares are not causal evidence. "
               "Do not compare nominal amounts across currencies.")
