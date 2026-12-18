"""Streamlit presentation for the matchmaking dashboard."""
from html import escape

import plotly.express as px
import streamlit as st

from dashboard import in_band

INDIGO = "#302282"
PURPLE = "#6b4df6"
CUBES = '<i></i>' * 4


def header():
    with st.container(key="topbar", horizontal=True, vertical_alignment="center", gap="small"):
        st.html(f'<div class="identity"><div class="brand">{CUBES}</div><h1>Matchmaking</h1></div>', width="content")
        with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center",
                          gap="xsmall", key="navigation"):
            data_menu = st.popover("Data", icon=":material/folder_open:")
            page = st.pills("View", ["Overview", "Ask agent"], default="Overview",
                            required=True, label_visibility="collapsed", key="view")
    return data_menu, page


def filters(data):
    with st.container(key="ask"):
        question = st.chat_input("Ask about age, religion, dating or income…", max_chars=300, key="question")
    religions = list(data.Religion.unique())
    preferred = ["Same", "Mixed", "None"]
    choices = [r for r in preferred if r in religions] + [r for r in religions if r not in preferred]
    with st.container(key="filters", horizontal=True, gap="small"):
        religion = st.pills("Religion", ["All", *choices], default="All", required=True)
        dating = st.pills("Dating", ["All", "0–6 mo", "6–12 mo", "12+ mo"], default="All", required=True)
    if religion != "All":
        data = data[data.Religion == religion]
    months = data.DateMth
    if dating == "0–6 mo":
        data = data[months <= 6]
    elif dating == "6–12 mo":
        data = data[(months > 6) & (months <= 12)]
    elif dating == "12+ mo":
        data = data[months > 12]
    return question, data


def plot(chart, title):
    chart.update_layout(
        height=285, margin=dict(t=12, b=12, l=8, r=12), showlegend=False,
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#656b7d", size=12), hovermode="closest",
    )
    chart.update_xaxes(title=None, showgrid=False, automargin=True, nticks=10)
    chart.update_yaxes(title=None, range=[-2, 104], dtick=25, ticksuffix="%",
                       gridcolor="rgba(95,108,130,.12)", zeroline=False, automargin=True)
    st.plotly_chart(chart, theme=None, width="stretch", config={"displayModeBar": False}, alt=title)


def age_chart(data, table):
    st.html(f'''<div class="chart-heading">
        <div><h3>Success by age at marriage</h3><p>Dashed lines mark the age limits</p></div>
        <div class="counter"><b>{in_band(data).sum():,}</b>couples in band</div></div>
        <div class="legend"><span>Wife ≤ 36</span><span>Husband ≤ 39</span></div>''')
    chart = px.line(table, x="Age", y="Success rate (%)", color="Partner",
                    color_discrete_map={"Wife": PURPLE, "Husband": INDIGO}, custom_data=["Couples"])
    for trace in chart.data:
        trace.update(mode="lines+markers", line_width=2.7,
                     marker=dict(color="white", size=7, symbol="circle" if trace.name == "Wife" else "diamond",
                                 line=dict(width=2, color=trace.line.color)),
                     hovertemplate="Age %{x}<br>%{y:.1f}% success<br>%{customdata[0]:,} couples<extra>%{fullData.name}</extra>")
    for age, color in [(36, PURPLE), (39, INDIGO)]:
        if table.Age.min() <= age < table.Age.max():
            chart.add_vline(x=age+.5, line_dash="dash", line_color=color, line_width=1.4)
    plot(chart, "Success by age at marriage")


def dating_chart(data):
    monthly = data.groupby([data.DateMth // 1, in_band(data).rename("Inside")]).Success.agg(
        couples="size", rate="mean").reset_index()
    monthly["rate"] *= 100
    monthly["Band"] = monthly.Inside.map({True: "In band", False: "Outside band"})
    def stat(inside, label):
        group = data.loc[in_band(data) == inside, "Success"]
        rate = f"{group.mean():.1%}" if len(group) else "—"
        return f'<div>{label}<strong>{rate}</strong></div>'
    st.html(f'''<div class="chart-heading"><div><h3>Success by months of dating</h3>
        <p>Whole months · Current filters</p></div></div>
        <div class="compare">{stat(True, "In band")}{stat(False, "Outside band")}</div>''')
    chart = px.line(monthly, x="DateMth", y="rate", color="Band", custom_data=["couples"],
                    color_discrete_map={"In band": PURPLE, "Outside band": "#302282"})
    for trace in chart.data:
        trace.update(line_width=2.6, mode="lines" if len(trace.x) > 1 else "markers",
                     hovertemplate="%{x} months<br>%{y:.1f}% success<br>%{customdata[0]:,} couples<extra>%{fullData.name}</extra>")
        if trace.name == "In band":
            trace.update(fill="tozeroy", fillcolor="rgba(107,77,246,.13)")
        else:
            trace.update(line_dash="dot")
    plot(chart, "Success by dating month inside and outside the age band")


def suggestions():
    st.html('''<div class="agent-intro">
        <h2>Ask the data</h2><p>Choose a question to see results for the current filters.</p></div>''')
    for label in ["How do age bands compare?", "Does dating longer help?",
                  "How does religion compare?", "Does income matter?"]:
        st.button(label, on_click=queue_question, args=(label,))


def queue_question(label):
    st.session_state.pending = label
    st.session_state.view = "Ask agent"


def show_outcomes(data, tables):
    with st.container(key="outcomes"):
        left, right = st.columns(2)
        with left:
            age_chart(data, tables["age"])
        with right:
            dating_chart(data)
    with st.container(key="breakdowns"):
        for column, (name, label, color) in zip(st.columns(2), [
            ("age_band", "Success by age band", INDIGO), ("religion", "Success by religion", PURPLE)
        ]):
            with column:
                st.markdown(f"**{label}**")
                chart = px.bar(tables[name], x="Group", y="Success rate (%)", custom_data=["Couples"],
                               color_discrete_sequence=[color])
                chart.update_traces(texttemplate="%{y:.1f}%", textposition="outside", cliponaxis=False,
                                    marker_cornerradius=6,
                                    hovertemplate="%{x}<br>%{y:.1f}% success<br>%{customdata[0]:,} couples<extra></extra>")
                chart.update_xaxes(type="category")
                plot(chart, label)
    with st.container(key="agent"):
        suggestions()


def show_answer(answer, count):
    rows, measure = answer.rows, answer.measure
    label = rows.columns[0]
    with st.container(key="answer", border=True):
        st.subheader("Summary")
        st.html(f'<div class="answer-summary">{escape(answer.summary)}</div>')
        if answer.notice:
            st.caption(answer.notice)
        if (rows.iloc[:, 1] < 30).any():
            st.caption("At least one group has fewer than 30 observations. Interpret small groups cautiously.")

        is_rate = measure == "Success rate (%)"
        title = f"{measure} by {label.lower()}"
        if len(rows) == 1 and is_rate:
            title = "Successful and unsuccessful couples"
            success = rows["Successful couples"].iat[0]
            chart = px.pie(
                names=["Successful", "Unsuccessful"], values=[success, rows.Couples.iat[0] - success],
                hole=.55, color_discrete_sequence=[PURPLE, "#dcd5ff"],
            )
            chart.update_traces(textinfo="percent+label", textposition="inside", sort=False)
            chart.update_layout(showlegend=False)
        else:
            suffix = "%" if is_rate else ""
            if rows[label].dtype.kind in "iuf" and len(rows) > 1:
                chart = px.line(rows, x=label, y=measure, markers=True, color_discrete_sequence=[PURPLE])
            else:
                chart = px.bar(rows, x=label, y=measure, text=measure, color_discrete_sequence=[PURPLE])
                chart.update_traces(marker_cornerradius=6, texttemplate="%{y:,}" + suffix,
                                    textposition="outside", cliponaxis=False)
                chart.update_xaxes(type="category")
            chart.update_traces(hovertemplate="%{x}<br>%{y:,}" + suffix + "<extra></extra>")
            chart.update_yaxes(title=None, rangemode="tozero", ticksuffix=suffix,
                               range=[0, 106] if is_rate else None, gridcolor="#e6e5ee")
            chart.update_xaxes(title=None, automargin=True)
        chart.update_layout(height=290, margin=dict(t=24, l=12, r=12, b=12),
                            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.markdown(f"**{title}**")
        st.plotly_chart(chart, key="answer_chart", theme=None, width="stretch", alt=title,
                        config={"displayModeBar": False})
        st.markdown("**Supporting data**")
        st.dataframe(rows, hide_index=True, width="stretch")
        st.markdown("**SQL query used**")
        st.caption(f"SQLite · filtered_couples contains {count:,} valid records after the current filters.")
        if "IncomeGroup" in answer.sql:
            st.caption("IncomeGroup uses up to four income quantiles calculated after filtering. Equal incomes stay together.")
        st.code(answer.sql, language="sql")
