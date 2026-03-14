import streamlit as st
import random
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Newcomb's Paradox Simulator",
    page_icon="🔮",
    layout="wide",
)

# ── Shared state ─────────────────────────────────────────────────────────────
def init_state():
    defaults = {
        "history": [],          # list of round dicts
        "predictor_acc": 0.95,  # probability predictor is correct
        "round_count": 0,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()

# ── Simulation logic ──────────────────────────────────────────────────────────
BOX_A_AMOUNT = 1_000        # always visible in Box A
BOX_B_WIN    = 1_000_000    # in Box B when predictor expects one-box

def simulate_round(strategy: str, predictor_acc: float) -> dict:
    """
    strategy: 'one_box' | 'two_box'
    Returns a dict with prediction, box_b_contents, chosen_strategy, payout.
    """
    # Predictor guesses correctly with probability predictor_acc
    correct_prediction = random.random() < predictor_acc

    if correct_prediction:
        predicted = strategy          # predictor matches player
    else:
        predicted = "two_box" if strategy == "one_box" else "one_box"

    box_b = BOX_B_WIN if predicted == "one_box" else 0

    if strategy == "one_box":
        payout = box_b
    else:
        payout = BOX_A_AMOUNT + box_b

    return {
        "round": st.session_state.round_count + 1,
        "strategy": strategy,
        "predicted": predicted,
        "correct_prediction": correct_prediction,
        "box_b": box_b,
        "payout": payout,
    }

def run_batch(strategy: str, n: int, predictor_acc: float):
    for _ in range(n):
        st.session_state.round_count += 1
        result = simulate_round(strategy, predictor_acc)
        result["round"] = st.session_state.round_count
        st.session_state.history.append(result)

def reset():
    st.session_state.history = []
    st.session_state.round_count = 0

# ── UI ────────────────────────────────────────────────────────────────────────
st.title("🔮 Newcomb's Paradox Simulator")

# ── Explanation ───────────────────────────────────────────────────────────────
with st.expander("📖 What is Newcomb's Paradox?", expanded=True):
    col1, col2 = st.columns([3, 2])
    with col1:
        st.markdown("""
**The Setup**

An almost-infallible predictor called **Omega** has already placed money in two boxes:

| Box | Visibility | Contents |
|-----|-----------|---------|
| 🟦 **Box A** | Transparent | Always **$1,000** |
| ⬛ **Box B** | Opaque | **$1,000,000** *or* **$0** |

Omega predicted whether you'd take **one box** or **both boxes** — *before* you decide.

- If Omega predicted **"one-box"** → Box B contains **$1,000,000**
- If Omega predicted **"two-box"** → Box B contains **$0**

Omega's prediction accuracy is configurable (default: **95%**).

---

**The Two Arguments**

🟢 **One-box** *(Expected Value reasoning)*
With a 95% accurate predictor, one-boxing yields ~$950,000 in expectation vs. ~$51,000 for two-boxing.

🔴 **Two-box** *(Dominance reasoning)*
The money is already in the box. Regardless of what's in Box B, taking *both* boxes always nets you $1,000 more. So two-boxing *dominates* one-boxing.

This tension between two valid-seeming arguments is **Newcomb's Paradox**.
        """)
    with col2:
        # Expected value illustration
        acc = st.session_state.predictor_acc
        ev_one  = acc * BOX_B_WIN + (1 - acc) * 0
        ev_two  = acc * BOX_A_AMOUNT + (1 - acc) * (BOX_A_AMOUNT + BOX_B_WIN)
        fig_ev = go.Figure(go.Bar(
            x=["One-box", "Two-box"],
            y=[ev_one, ev_two],
            marker_color=["#4CAF50", "#F44336"],
            text=[f"${ev_one:,.0f}", f"${ev_two:,.0f}"],
            textposition="outside",
        ))
        fig_ev.update_layout(
            title=f"Expected Value (accuracy={acc:.0%})",
            yaxis_title="Expected Payout ($)",
            yaxis_tickprefix="$",
            yaxis_tickformat=",",
            height=320,
            margin=dict(t=50, b=20),
            showlegend=False,
        )
        st.plotly_chart(fig_ev, use_container_width=True)

st.divider()

# ── Controls ──────────────────────────────────────────────────────────────────
st.subheader("⚙️ Settings & Play")

ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([2, 2, 1])

with ctrl_col1:
    new_acc = st.slider(
        "Predictor accuracy",
        min_value=0.50, max_value=1.00, step=0.01,
        value=st.session_state.predictor_acc,
        format="%.0f%%",
        help="How often Omega's prediction is correct.",
    )
    if new_acc != st.session_state.predictor_acc:
        st.session_state.predictor_acc = new_acc

with ctrl_col2:
    batch_n = st.select_slider(
        "Rounds per click",
        options=[1, 5, 10, 50, 100, 500, 1000],
        value=10,
    )

with ctrl_col3:
    st.markdown("<br>", unsafe_allow_html=True)  # vertical alignment
    if st.button("🔄 Reset all", use_container_width=True):
        reset()
        st.rerun()

play_col1, play_col2 = st.columns(2)

with play_col1:
    if st.button(
        "⬛ Take **only Box B** (one-box)",
        use_container_width=True,
        type="primary",
    ):
        run_batch("one_box", batch_n, st.session_state.predictor_acc)
        st.rerun()

with play_col2:
    if st.button(
        "🟦⬛ Take **both boxes** (two-box)",
        use_container_width=True,
    ):
        run_batch("two_box", batch_n, st.session_state.predictor_acc)
        st.rerun()

# ── Results ───────────────────────────────────────────────────────────────────
if not st.session_state.history:
    st.info("Hit a button above to start playing!")
    st.stop()

df = pd.DataFrame(st.session_state.history)

# Summary stats
one_df = df[df["strategy"] == "one_box"]
two_df = df[df["strategy"] == "two_box"]

st.divider()
st.subheader("📊 Results")

# KPI row
k1, k2, k3, k4, k5 = st.columns(5)
total_rounds = len(df)
one_count    = len(one_df)
two_count    = len(two_df)
avg_one = one_df["payout"].mean() if len(one_df) else 0
avg_two = two_df["payout"].mean() if len(two_df) else 0

k1.metric("Total rounds", f"{total_rounds:,}")
k2.metric("One-box rounds", f"{one_count:,}")
k3.metric("Two-box rounds", f"{two_count:,}")
k4.metric("Avg payout — one-box",  f"${avg_one:,.0f}", delta=f"${avg_one - avg_two:,.0f} vs two-box" if two_count else None)
k5.metric("Avg payout — two-box", f"${avg_two:,.0f}", delta=f"${avg_two - avg_one:,.0f} vs one-box" if one_count else None, delta_color="inverse")

# ── Charts ────────────────────────────────────────────────────────────────────
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    # Cumulative average payout over time, split by strategy
    df_sorted = df.sort_values("round").copy()
    df_sorted["cumavg"] = df_sorted.groupby("strategy")["payout"].transform(
        lambda x: x.expanding().mean()
    )
    # Separate traces
    fig_cum = go.Figure()
    colors = {"one_box": "#4CAF50", "two_box": "#F44336"}
    labels = {"one_box": "One-box", "two_box": "Two-box"}
    for strat, color in colors.items():
        sub = df_sorted[df_sorted["strategy"] == strat]
        if not sub.empty:
            fig_cum.add_trace(go.Scatter(
                x=sub["round"],
                y=sub["cumavg"],
                mode="lines",
                name=labels[strat],
                line=dict(color=color, width=2),
            ))
    fig_cum.update_layout(
        title="Cumulative Average Payout Over Rounds",
        xaxis_title="Round #",
        yaxis_title="Avg Payout ($)",
        yaxis_tickprefix="$",
        yaxis_tickformat=",",
        height=350,
        legend=dict(orientation="h", y=-0.2),
    )
    st.plotly_chart(fig_cum, use_container_width=True)

with chart_col2:
    # Distribution of payouts
    payout_values = sorted(df["payout"].unique())
    fig_dist = go.Figure()
    for strat, color in colors.items():
        sub = df[df["strategy"] == strat]
        if not sub.empty:
            fig_dist.add_trace(go.Histogram(
                x=sub["payout"],
                name=labels[strat],
                marker_color=color,
                opacity=0.75,
                xbins=dict(size=50_000),
            ))
    fig_dist.update_layout(
        title="Payout Distribution",
        xaxis_title="Payout ($)",
        yaxis_title="Count",
        barmode="overlay",
        xaxis_tickprefix="$",
        xaxis_tickformat=",",
        height=350,
        legend=dict(orientation="h", y=-0.2),
    )
    st.plotly_chart(fig_dist, use_container_width=True)

# ── Prediction accuracy breakdown ─────────────────────────────────────────────
st.divider()
st.subheader("🔮 Predictor Accuracy Breakdown")

acc_col1, acc_col2 = st.columns(2)

with acc_col1:
    correct_count   = df["correct_prediction"].sum()
    incorrect_count = len(df) - correct_count
    fig_acc = go.Figure(go.Pie(
        labels=["Correct prediction", "Wrong prediction"],
        values=[correct_count, incorrect_count],
        marker_colors=["#2196F3", "#FF9800"],
        hole=0.5,
    ))
    fig_acc.update_layout(
        title=f"Prediction Accuracy ({correct_count/len(df):.1%} correct)",
        height=320,
    )
    st.plotly_chart(fig_acc, use_container_width=True)

with acc_col2:
    # Show outcome breakdown table
    outcome_map = {
        ("one_box", True):  ("One-box + correct",  f"$1,000,000"),
        ("one_box", False): ("One-box + wrong",     "$0"),
        ("two_box", True):  ("Two-box + correct",   "$1,000"),
        ("two_box", False): ("Two-box + wrong",     "$1,001,000"),
    }
    rows = []
    for (strat, correct), (label, payout_str) in outcome_map.items():
        count = len(df[(df["strategy"] == strat) & (df["correct_prediction"] == correct)])
        pct   = count / len(df) * 100 if len(df) else 0
        rows.append({"Scenario": label, "Outcome": payout_str, "Occurrences": count, "Share": f"{pct:.1f}%"})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

# ── Recent history ────────────────────────────────────────────────────────────
with st.expander("📋 Recent round history (last 20)"):
    recent = df.tail(20).copy()
    recent["strategy"]    = recent["strategy"].map({"one_box": "One-box", "two_box": "Two-box"})
    recent["predicted"]   = recent["predicted"].map({"one_box": "One-box", "two_box": "Two-box"})
    recent["correct_prediction"] = recent["correct_prediction"].map({True: "✅", False: "❌"})
    recent["box_b"]       = recent["box_b"].apply(lambda x: f"${x:,}")
    recent["payout"]      = recent["payout"].apply(lambda x: f"${x:,}")
    recent = recent[["round", "strategy", "predicted", "correct_prediction", "box_b", "payout"]]
    recent.columns       = ["Round", "Your Choice", "Omega Predicted", "Correct?", "Box B Had", "Your Payout"]
    st.dataframe(recent[::-1], use_container_width=True, hide_index=True)

# ── Philosophy sidebar ────────────────────────────────────────────────────────
with st.sidebar:
    st.header("🧠 Philosophy Corner")
    st.markdown("""
**Schools of thought:**

**Evidential Decision Theory (EDT)**
Recommends **one-boxing** — choosing the action that is *evidence* of the best outcome. Because one-boxers find $1M in Box B far more often, EDT says choose one-box.

**Causal Decision Theory (CDT)**
Recommends **two-boxing** — you should act on *causal* power over outcomes. Since your choice cannot retroactively change what Omega put in the box, taking both always gives you $1,000 more. CDT says two-box.

**Functional Decision Theory (FDT)**
Recommends **one-boxing** — evaluate decisions based on the algorithm you *implement*. Omega simulates your algorithm; being a one-boxer causes the $1M to be there.

---

**Famous positions:**

- 🟢 Robert Nozick (introduced the paradox, 1969): *"I am inclined to think that one should take only Box B."*
- 🔴 David Lewis: *"Rational agents two-box."*
- 🟢 Derek Parfit: *"People who take just one box end up with $1M; people who take two get $1,000."*

---

**Key insight:**

The paradox reveals a deep split about *what rationality means*. Both arguments are logically valid — they just use different decision-theoretic frameworks.
    """)

    st.divider()
    st.caption("Simulation settings")
    st.caption(f"Predictor accuracy: **{st.session_state.predictor_acc:.0%}**")
    acc = st.session_state.predictor_acc
    ev_one = acc * BOX_B_WIN
    ev_two = acc * BOX_A_AMOUNT + (1 - acc) * (BOX_A_AMOUNT + BOX_B_WIN)
    st.caption(f"EV one-box:  **${ev_one:,.0f}**")
    st.caption(f"EV two-box: **${ev_two:,.0f}**")
    st.caption(f"EV favors: **{'one-box' if ev_one > ev_two else 'two-box'}**")
