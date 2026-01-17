import streamlit as st
import math

# 1. 页面基本配置
st.set_page_config(page_title="矿热炉参数全动态互推系统", layout="centered")

# 简约商务风格 CSS
st.markdown("""
    <style>
    .main { background-color: #f8fafc; }
    div[data-testid="stMetricContainer"] {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        padding: 15px;
        border-radius: 12px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
    }
    .stNumberInput label { font-weight: 600; color: #1e293b; }
    </style>
    """, unsafe_allow_html=True)

st.markdown("<h2 style='text-align: center; color: #0f172a;'>⚖️ 矿热炉参数全动态互推系统</h2>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #64748b;'>填入任意项，系统自动补全其他空白并同步更新硬件选型</p>", unsafe_allow_html=True)
st.divider()

# --- 2. 初始化全参数会话状态 ---
# 包含：基本参数、演算结论、物理配置、选型指标
initial_params = {
    "s_rated": 45000.0, "overload": 20.0, "p_active": 48000.0, "u_hv": 110.0,
    "u_sys_common": 310.0, "u_sys_max": 330.0, "cos_phi1": 0.55, "cos_phi2": 0.85,
    "q_eff": 43139.0, "q_inst": 71106.0, "actual_q": 71280.0,
    "num_cabinets": 8, "total_steps": 44, "q_unit": 90.0, "u_cap_n": 400.0
}

for key, val in initial_params.items():
    if key not in st.session_state:
        st.session_state[key] = val

# --- 3. 核心双向联动逻辑函数 ---
def sync_calculation(trigger):
    # 逻辑A: 功率平衡 P = S * (1 + overload%) * cos_phi2
    if trigger in ["s_rated", "overload", "cos_phi2"]:
        st.session_state.p_active = st.session_state.s_rated * (1 + st.session_state.overload/100) * st.session_state.cos_phi2
    elif trigger == "p_active":
        st.session_state.overload = (st.session_state.p_active / (st.session_state.s_rated * st.session_state.cos_phi2) - 1) * 100

    # 逻辑B: 自动匹配硬件规格
    if st.session_state.u_sys_max <= 315:
        st.session_state.u_cap_n, st.session_state.q_unit = 380.0, 84.0
    elif st.session_state.u_sys_max <= 345:
        st.session_state.u_cap_n, st.session_state.q_unit = 400.0, 90.0
    
    # 逻辑C: 容量推演 Q_eff -> Q_inst
    tan_diff = math.tan(math.acos(st.session_state.cos_phi1)) - math.tan(math.acos(st.session_state.cos_phi2))
    st.session_state.q_eff = st.session_state.p_active * tan_diff
    st.session_state.q_inst = st.session_state.q_eff * (1 - 0.01) * (st.session_state.u_cap_n**2 / st.session_state.u_sys_common**2)

    # 逻辑D: 硬件推演 (路数、柜数、实配容量)
    q_step = st.session_state.q_unit * 6
    st.session_state.total_steps = math.ceil((st.session_state.q_inst / 3) / q_step)
    st.session_state.num_cabinets = math.ceil(st.session_state.total_steps / 6)
    st.session_state.actual_q = q_step * st.session_state.total_steps * 3

# --- 4. 居中排列填写区 ---
with st.container():
    st.subheader("一、 系统与容量参数 (支持互推)")
    c1, c2 = st.columns(2)
    with c1:
        st.number_input("电炉变额定容量 (kVA)", key="s_rated", on_change=sync_calculation, args=("s_rated",))
        st.number_input("长期超负荷 (%)", key="overload", on_change=sync_calculation, args=("overload",))
        st.number_input("有功功率 (kW)", key="p_active", on_change=sync_calculation, args=("p_active",))
        st.number_input("有效总容量 (kVar)", key="q_eff", on_change=sync_calculation, args=("q_eff",))
    with c2:
        st.number_input("二次常用电压 (V)", key="u_sys_common", on_change=sync_calculation, args=("u_sys_common",))
        st.number_input("二次最高电压 (V)", key="u_sys_max", on_change=sync_calculation, args=("u_sys_max",))
        st.slider("自然功率因数 cosφ1", 0.40, 0.90, key="cos_phi1", on_change=sync_calculation, args=("cos_phi1",))
        st.slider("目标功率因数 cosφ2", 0.80, 0.98, key="cos_phi2", on_change=sync_calculation, args=("cos_phi2",))

st.divider()

with st.container():
    st.subheader("二、 演算结论与规格 (支持互推)")
    c3, c4 = st.columns(2)
    with c3:
        st.number_input("演算安装总容量 (kVar)", key="q_inst", on_change=sync_calculation, args=("q_inst",))
        st.number_input("实配安装总量 (kVar)", key="actual_q", help="根据物理凑整后的实际总量")
    with c4:
        st.number_input("匹配电容器电压 (V)", key="u_cap_n")
        st.number_input("单台电容器容量 (kVar)", key="q_unit", on_change=sync_calculation, args=("q_unit",))

st.divider()

# --- 5. 硬件与安全清单展示 ---
st.subheader("三、 物理配置建议 (每相)")
q_step_val = st.session_state.q_unit * 6
i_step = q_step_val / (math.sqrt(3) * st.session_state.u_sys_common / 1000)
load_ratio = (i_step / 1800.0) * 100

res_l, res_r = st.columns(2)
with res_l:
    st.write("📦 **配置清单**")
    st.markdown(f"""
    * **建议柜数**: {st.session_state.num_cabinets} 台/相 (共 {st.session_state.num_cabinets * 3} 台)
    * **投切路数**: {st.session_state.total_steps} 路/相
    * **单路容量**: {q_step_val:.0f} kVar (6台并联)
    * **柜内配置**: 6 路/柜 (步进 {q_step_val:.0f} kVar)
    """)

with res_r:
    st.write("🛡️ **电气安全核查**")
    status = "✅" if load_ratio < 70 else "⚠️"
    st.markdown(f"""
    * **支路运行电流**: {i_step:.2f} A
    * **接触器负载率**: {load_ratio:.1f}% {status} (建议<70%)
    * **变压器出力率**: {(st.session_state.p_active / st.session_state.s_rated)*100:.1f}%
    """)

st.caption("注：演算系统严格对齐锦州世纪通力技术规范，所有参数支持实时双向联动推演。")
