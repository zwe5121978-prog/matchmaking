"""The six overview cards. Only calculated numbers and fixed labels enter the HTML."""
from html import escape

import streamlit as st

from dashboard import in_band


def heading(number, section, title):
    return (f'<div class="eyebrow"><b>{number:02}</b>{section}</div>'
            f'<h2>{title}</h2>')


def portraits():
    # Decorative illustrations, independent of the uploaded records.
    styles = [
        ("#ede2ce", "#e5ab82", "#462830", "#7246b8", "M7 24Q6 2 24 3Q42 4 41 27Q31 13 21 12Q18 21 7 24"),
        ("#d7d8ff", "#fcd0ae", "#29222c", "#433570", "M8 23Q3 2 24 4Q47 3 40 25L31 13L29 18L20 14Z"),
        ("#ffd9b9", "#935639", "#2a1b20", "#f7f0df", "M9 19Q1 10 10 8Q9 2 17 4Q22 -2 28 4Q38 1 38 9Q47 12 38 21L34 14L14 15Z"),
        ("#dfede3", "#eaba94", "#47342d", "#536782", "M9 24Q2 9 12 7Q13 1 33 4L40 2Q43 15 37 23L35 14Q28 19 13 15Z"),
        ("#f7ccdc", "#ca845d", "#532c25", "#37314a", "M6 25Q5 2 23 3Q44 2 42 31L33 21L25 11Q18 20 6 25"),
    ]
    faces = []
    for i, (bg, skin, hair, top, fringe) in enumerate(styles):
        back = '<path d="M6 42V22C6 -4 42 -4 42 22V42Z" fill="' + hair + '"/>' if i in (0, 4) else ""
        faces.append(f'''<svg viewBox="0 0 48 48"><rect width="48" height="48" fill="{bg}"/>{back}
          <path d="M2 50Q3 37 24 36T46 50" fill="{top}"/><rect x="19" y="30" width="10" height="11" rx="4" fill="{skin}"/>
          <ellipse cx="24" cy="22" rx="13" ry="15" fill="{skin}"/><path d="{fringe}" fill="{hair}"/>
          <g fill="#241c2c"><circle cx="19" cy="23" r="1.3"/><circle cx="29" cy="23" r="1.3"/></g>
          <path d="M20 29Q24 34 28 29" fill="none" stroke="#652d35" stroke-width="1.5" stroke-linecap="round"/></svg>''')
    return '<div class="portraits" aria-hidden="true">' + "".join(faces) + '</div>'


def phone(label, count, rate, detail):
    """A miniature report with a progress ring scaled to its success rate."""
    value = f"{rate:.1f}%" if count else "—"
    progress = rate if count else 0
    return f'''<div class="device">
        <div class="notch"></div>
        <div class="screen-title"><i></i>{label}</div>
        <div class="mini-report">
            <div class="dial" style="--progress:{progress:.3f}%"><b>{value}</b></div>
            <span>Success rate</span>
        </div>
        <div class="mini-count">{count:,} couples</div>
        <div class="mini-detail">{detail}</div>
    </div>'''


def income_phones(table):
    result = []
    for index, (_, row) in enumerate(table.iterrows(), 1):
        label = "All incomes" if len(table) == 1 else f"Group {index}"
        detail = f'{row["Minimum income"]:,.0f} – {row["Maximum income"]:,.0f}'
        result.append(f'''<div class="step" title="{label} · {detail}"><span>{label}</span>
            {phone("Income", row["Couples"], row["Success rate (%)"], detail)}</div>''')
    return "".join(result)


def band_phones(data, mask):
    screens = []
    for label, subset, detail in [
        ("Outside band", data[~mask], "One or both above limit"),
        ("In band", data[mask], "Both within limits"),
        ("Overall", data, "All filtered couples"),
    ]:
        screens.append(phone(label, len(subset), subset.Success.mean()*100, detail))
    return "".join(screens)


def religion_bars(table):
    bars = []
    for _, row in table.iterrows():
        label = escape(str(row["Group"]))
        rate = row["Success rate (%)"]
        bars.append(f'''<div class="group-rate"><div><span>{label}</span><b>{rate:.1f}%</b></div>
            <div class="track"><i style="width:{rate:.1f}%"></i></div></div>''')
    return "".join(bars)


def show_overview(data, tables):
    mask = in_band(data)
    women, men = int((data.AgeF <= 36).sum()), int((data.AgeM <= 39).sum())
    gap = women - men
    balance = f"{abs(gap):,} {'more' if gap > 0 else 'fewer'} women" if gap else "Equal counts"
    share = (f"Women make up {women / (women + men):.1%} of people in the age band."
             if women + men else "No women aged 36 or younger or men aged 39 or younger.")
    if not women + men:
        balance = "No one in range"
    inside = f"{data.loc[mask, 'Success'].mean():.1%}" if mask.any() else "—"
    income = tables["income"]
    income_label = "Lowest to highest" if len(income) > 1 else "Single income group"
    success = int(data.Success.sum())
    st.html(f'''
    <div class="overview-grid">
      <section class="panel summary">
        {heading(1, "Overview", f"{len(data):,} couples in view")}
        <div class="facts">
          <div>In age band <span>{mask.sum():,}</span></div>
          <div>Outside band <span>{(~mask).sum():,}</span></div>
          <div>Median dating time <span>{data.DateMth.median():g} mo</span></div>
        </div>
      </section>
      <section class="panel balance">
        {heading(2, "Market balance", balance)}
        <div class="subcopy">{share}</div>
        {portraits()}
        <div class="pair"><span>{women:,} women</span><span>{men:,} men</span></div>
      </section>
      <section class="panel wide income">
        {heading(3, "Income", "Success by husband’s income")}
        <div class="subcopy">{income_label}</div>
        <div class="steps">{income_phones(income)}</div>
      </section>
      <section class="panel wide band">
        {heading(4, "Age band", "Both partners within the age limits")}
        <div class="band-value"><strong>{inside}</strong>In-band success</div>
        <div class="stack">{band_phones(data, mask)}</div>
      </section>
      <section class="panel religion">
        {heading(5, "Religion", "Success by religion match")}
        <div class="groups">{religion_bars(tables["religion"])}</div>
      </section>
      <section class="panel overall">
        {heading(6, "Outcomes", "Overall success rate")}
        <div class="headline">{data.Success.mean()*100:.1f}<span>%</span></div>
        <div class="checks">
          <div>{success:,} successful couples</div>
          <div>{len(data)-success:,} unsuccessful couples</div>
          <div>{len(data):,} total couples</div>
        </div>
      </section>
    </div>''')
