"""GRAD-RL operator dashboard (Streamlit). Talks to api/server.py.

Run:  streamlit run dashboard/app.py        (API must be running on http://127.0.0.1:8000)
"""

import altair as alt
import pandas as pd
import requests
import streamlit as st

API = "http://127.0.0.1:8000"
st.set_page_config(page_title="GRAD-RL", layout="wide")

STATUS = {  # reserved status colours, always shown with an icon and a label
    "NORMAL": ("#1f8a4c", "●", "Normal"),
    "ATTACK": ("#c62828", "▲", "Attack detected"),
    "UNKNOWN_ANOMALY": ("#ef6c00", "◆", "Unknown anomaly"),
    "K2_ONLY_ALERT": ("#f9a825", "■", "K2-only alert"),
}
MODE = {"AUTONOMOUS": ("#1565c0", "Autonomous"), "HUMAN_APPROVAL": ("#c62828", "Human approval"),
        "NO_ACTION": ("#616161", "Monitoring")}
LINE = "#1565c0"


def get(path, **params):
    try:
        r = requests.get(API + path, params=params, timeout=5)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.session_state["api_error"] = str(e)
        return None


def post(path, body):
    try:
        r = requests.post(API + path, json=body, timeout=180)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None


# ------------------------------------------------------------------ sidebar
st.sidebar.title("GRAD-RL")
st.sidebar.caption("K1 LSTM-AE → K2 XGBoost → K3 graph risk → IFTTT → K4 PPO → gate → XAI")
dataset = st.sidebar.selectbox("Dataset", ["swat", "grfics"])
with st.sidebar:
    with st.spinner("Loading dataset (first time ~40 s for SWaT)…"):
        attacks = get("/attacks", dataset=dataset) or []
if attacks:
    labels = {f"#{a['attack']} {a['class']} ({a['split']}) {a['start'][:16]}": a["attack"] for a in attacks}
    default = next((i for i, a in enumerate(attacks) if a["split"] == "test"), 0)
    choice = st.sidebar.selectbox("Attack to replay", list(labels), index=default)
    speed = st.sidebar.slider("Replay speed (rows per second)", 1, 100, 20)
    lead = st.sidebar.slider("Normal lead-in (s)", 30, 600, 120, step=30)
    c1, c2 = st.sidebar.columns(2)
    if c1.button("▶ Start", use_container_width=True):
        post("/replay", {"dataset": dataset, "attack": labels[choice], "speed": speed, "lead": lead})
        st.session_state["points"] = []
    if c2.button("■ Stop", use_container_width=True):
        post("/stop", {})
else:
    st.sidebar.warning("API not reachable or no attacks. Start: uvicorn api.server:app --port 8000")

st.session_state.setdefault("points", [])


def line(df, y, title, rule=None, window=None, fmt=".2f"):
    base = alt.Chart(df).encode(x=alt.X("t:T", title=None))
    layers = []
    if window:
        w = pd.DataFrame([{"a": window[0], "b": window[1], "label": "attack window"}])
        layers.append(alt.Chart(w).mark_rect(color="#c62828", opacity=0.08).encode(x="a:T", x2="b:T"))
    layers.append(base.mark_line(color=LINE, strokeWidth=2).encode(
        y=alt.Y(f"{y}:Q", title=None),
        tooltip=[alt.Tooltip("t:T", title="time", format="%H:%M:%S"), alt.Tooltip(f"{y}:Q", title=title, format=fmt),
                 alt.Tooltip("status:N"), alt.Tooltip("action:N")]))
    if rule is not None:
        layers.append(alt.Chart(pd.DataFrame({"v": [rule]})).mark_rule(color="#757575", strokeDash=[4, 4]).encode(y="v:Q"))
    return alt.layer(*layers).properties(title=title, height=170).configure_axis(gridColor="#eeeeee")


@st.fragment(run_every=1.0)
def live():
    pts = st.session_state["points"]
    s = get("/state", since=len(pts))
    if not s:
        st.error(f"Cannot reach the API at {API}: {st.session_state.get('api_error', '')}")
        return
    pts.extend(s["points"])
    latest = s.get("latest")
    last = pts[-1] if pts else None

    # ---------------- headline tiles
    t = st.columns(5)
    if last:
        col, icon, lab = STATUS.get(last["status"], ("#616161", "•", last["status"]))
        t[0].markdown(f"**Status**<br><span style='color:{col};font-size:1.4em'>{icon} {lab}</span>", unsafe_allow_html=True)
        t[1].metric("Technique (K2)", last["technique"], f"{last['confidence']:.0%} confidence", delta_color="off")
        t[2].metric("Risk (K3 + rules)", f"{last['risk']:.1f} / 10")
        t[3].metric("Hazard index", f"{last['hazard']:.2f}", "1.0 = safety limit", delta_color="off")
        mc, ml = MODE.get(last["mode"], ("#616161", last["mode"]))
        t[4].markdown(f"**Response**<br><span style='color:{mc};font-size:1.2em'>{last['action']}</span><br>{ml}",
                      unsafe_allow_html=True)
    st.caption(f"Replay {'running' if s['running'] else 'stopped'} · attack #{s['attack']} · "
               f"attack window {s['attack_window'][0][:19] if s['attack_window'] else '-'} → "
               f"{s['attack_window'][1][11:19] if s['attack_window'] else '-'} · {len(pts)} decisions")

    # ---------------- time series (one measure per chart)
    if pts:
        df = pd.DataFrame(pts[-1500:])
        df["t"] = pd.to_datetime(df["t"])
        win = s["attack_window"]
        g = st.columns(3)
        g[0].altair_chart(line(df, "k1_ratio", "K1 score / threshold", rule=1.0, window=win), use_container_width=True)
        g[1].altair_chart(line(df, "risk", "Risk (0-10)", rule=9.0, window=win, fmt=".1f"), use_container_width=True)
        g[2].altair_chart(line(df, "hazard", "Hazard index", rule=1.0, window=win), use_container_width=True)

    # ---------------- approvals
    if s["pending"]:
        st.subheader("Waiting for operator approval")
        for a, info in s["pending"].items():
            c = st.columns([3, 1, 1])
            c[0].markdown(f"**{a}** at {info['t'][11:19]} · risk {info['risk']} · {'; '.join(info['reasons'])}")
            if c[1].button("Approve", key=f"ap_{a}"):
                post("/approve", {"action": a, "approve": True})
            if c[2].button("Reject", key=f"rj_{a}"):
                post("/approve", {"action": a, "approve": False})

    left, right = st.columns([3, 2])
    with left:
        st.subheader("Explanation (XAI)")
        if latest:
            st.text(latest["narrative"])
            rep = latest["report"]
            if rep.get("invariants"):
                st.markdown("**Physics / control-logic checks violated**")
                st.dataframe(pd.DataFrame(rep["invariants"]), hide_index=True, use_container_width=True)
            if rep.get("technique"):
                tech = rep["technique"]
                st.markdown(f"**{tech['id']} {tech['name']}** · tactic {tech['tactic']} · exposure {tech['exposure']} · "
                            f"sustainment {tech['sustainment']} · consequence risk {tech['consequence_risk']}")
                steps = [{"step": s_["technique"] + " " + s_["name"], "from": s_["from"], "to": s_["to"],
                          "weaknesses": ", ".join(f"{w['cwe']} ({w['status']})" for w in s_["weaknesses"]) or "-"}
                         for s_ in tech["steps"]]
                st.dataframe(pd.DataFrame(steps), hide_index=True, use_container_width=True)
                st.dataframe(pd.DataFrame(tech["impacted_assets"])[["asset", "probability", "impact", "cvss_weighted", "betweenness"]],
                             hide_index=True, use_container_width=True)
            with st.expander("Full JSON report"):
                st.json(rep)
        else:
            st.info("No incident yet. Start a replay from the sidebar.")
    with right:
        st.subheader("Topology and cascade")
        topo = get("/topology")
        if topo:
            imp = {}
            if latest and latest["report"].get("technique"):
                names = {n["name"]: n["id"] for n in topo["nodes"]}
                for a in latest["report"]["technique"]["impacted_assets"]:
                    imp[names.get(a["asset"], a["asset"])] = a["impact"]
            target = last.get("target") if last else None
            dot = ["digraph G { rankdir=LR; node [shape=box, style=\"rounded,filled\", fontname=Helvetica, fontsize=10];"]
            for n in topo["nodes"]:
                v = imp.get(n["id"], 0.0)
                # sequential single-hue ramp (light -> dark red) for impact
                fill = "#ffffff" if v == 0 else ("#fde0dd" if v < 0.4 else "#fa9fb5" if v < 0.7 else "#c51b8a")
                font = "white" if v >= 0.7 else "black"
                pen = ", penwidth=3, color=\"#000000\"" if n["id"] == target else ""
                dot.append(f'"{n["id"]}" [label="{n["id"]}\\n{n["level"]}{"  u=" + format(v, ".2f") if v else ""}", '
                           f'fillcolor="{fill}", fontcolor="{font}"{pen}];')
            for e in topo["edges"]:
                style = "dashed" if e["type"] in ("data", "sensing", "interlock") else "solid"
                dot.append(f'"{e["src"]}" -> "{e["dst"]}" [style={style}, color="#9e9e9e", arrowsize=0.6];')
            dot.append("}")
            st.graphviz_chart("\n".join(dot), use_container_width=True)
            st.caption("Fill = K3 impact u(v) (darker = higher); thick border = K1 culprit asset; dashed = data/sensing edges.")
        st.subheader("Action log")
        if s["log"]:
            st.dataframe(pd.DataFrame(s["log"][::-1]), hide_index=True, use_container_width=True, height=220)


st.title("GRAD-RL — autonomous ICS defence demo")
live()
