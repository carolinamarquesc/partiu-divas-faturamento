import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date
import gspread
from google.oauth2.service_account import Credentials

st.set_page_config(
    page_title="Partiu Divas | Faturamento & BI",
    page_icon="💖",
    layout="wide"
)

st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(135deg, #FFF5F8 0%, #FFFFFF 50%, #FFE6F0 100%);
    }
    h1, h2, h3 {
        color: #D90452 !important;
        font-family: 'sans-serif';
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border-left: 5px solid #F40B63;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 4px 10px rgba(244, 11, 99, 0.08);
    }
    .stButton>button {
        background-color: #F40B63;
        color: white;
        border-radius: 8px;
        border: none;
        font-weight: bold;
    }
    .stButton>button:hover {
        background-color: #C2064D;
        color: white;
    }
    </style>
""", unsafe_allow_html=True)

def check_password():
    if "password_correct" not in st.session_state:
        st.session_state["password_correct"] = False

    if st.session_state["password_correct"]:
        return True

    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        try:
            st.image("logo.png", width=220)
        except:
            st.markdown("## 💖 Partiu Divas")
        st.subheader("Acesso Restrito - Gestão Financeira")
        senha = st.text_input("Digite a senha administrativa:", type="password")
        if st.button("Entrar no Painel", use_container_width=True):
            if senha == st.secrets.get("SENHA_ADMIN", "divas2026"):
                st.session_state["password_correct"] = True
                st.rerun()
            else:
                st.error("Senha incorreta. Acesso negado.")
    return False

if not check_password():
    st.stop()

@st.cache_resource
def conectar_sheets():
    scopes = [
        "https://googleapis.com",
        "https://googleapis.com"
    ]
    creds = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"], scopes=scopes
    )
    client = gspread.authorize(creds)
    return client.open("Partiu_Divas_Faturamento")

try:
    sheet = conectar_sheets()
except Exception as e:
    st.error("Erro ao conectar com o Google Sheets. Verifique as credenciais nos Secrets.")
    st.stop()

def carregar_aba(nome_aba):
    ws = sheet.worksheet(nome_aba)
    dados = ws.get_all_records()
    return pd.DataFrame(dados)

def calcular_idade(data_nasc_str, data_ref=None):
    try:
        nasc = pd.to_datetime(data_nasc_str, dayfirst=True).date()
        ref = data_ref if data_ref else date.today()
        return ref.year - nasc.year - ((ref.month, ref.day) < (nasc.month, nasc.day))
    except:
        return None

def faixa_etaria(idade):
    if pd.isna(idade) or idade == "":
        return "Não informada"
    idade = int(idade)
    if idade < 26:
        return "18 a 25 anos"
    elif idade < 36:
        return "26 a 35 anos"
    elif idade < 46:
        return "36 a 45 anos"
    elif idade < 56:
        return "46 a 55 anos"
    else:
        return "56+ anos"

col_logo, col_titulo = st.columns([1, 4])
with col_logo:
    try:
        st.image("logo.png", width=150)
    except:
        st.markdown("## 💖 Partiu Divas")
with col_titulo:
    st.title("Painel de Faturamento, Custos & BI")
    st.caption("Gestão exclusiva Partiu Divas • Dados protegidos")

df_viagens = carregar_aba("Viagens")
df_divas = carregar_aba("Divas")
df_vendas = carregar_aba("Vendas")
df_custos = carregar_aba("Custos")

aba_bi, aba_venda, aba_custo, aba_cadastros, aba_feedback = st.tabs([
    "📊 Dashboard Power BI",
    "💸 Nova Venda / Pagamento",
    "🧾 Lançar Custos",
    "👯‍♀️ Viagens & Divas",
    "⭐ Pós-Viagem (Feedback)"
])

with aba_bi:
    st.subheader("Filtros de Análise")
    f_col1, f_col2 = st.columns(2)
    
    anos_disponiveis = sorted(list(set(df_vendas["Ano"].dropna().astype(str).tolist() + [str(date.today().year)])), reverse=True) if not df_vendas.empty else [str(date.today().year)]
    with f_col1:
        ano_sel = st.selectbox("Selecione o Ano:", ["Todos"] + anos_disponiveis)
    
    viagens_filtradas_lista = df_viagens["Nome_Viagem"].unique().tolist() if not df_viagens.empty else []
    with f_col2:
        viagem_sel = st.selectbox("Selecione a Viagem:", ["Todas"] + viagens_filtradas_lista)

    v_df = df_vendas.copy()
    c_df = df_custos.copy()
    vg_df = df_viagens.copy()

    if not v_df.empty:
        v_df = v_df[v_df["Status"] != "Cancelado/Reembolsado"]
        if ano_sel != "Todos":
            v_df = v_df[v_df["Ano"].astype(str) == ano_sel]
        if viagem_sel != "Todas":
            v_df = v_df[v_df["Nome_Viagem"] == viagem_sel]

    if not c_df.empty:
        if ano_sel != "Todos":
            c_df = c_df[c_df["Ano"].astype(str) == ano_sel]
        if viagem_sel != "Todas":
            c_df = c_df[c_df["Nome_Viagem"] == viagem_sel]

    if not vg_df.empty:
        if ano_sel != "Todos":
            vg_df = vg_df[vg_df["Ano"].astype(str) == ano_sel]
        if viagem_sel != "Todas":
            vg_df = vg_df[vg_df["Nome_Viagem"] == viagem_sel]

    faturamento_contratado = pd.to_numeric(v_df["Valor_A_Pagar"], errors="coerce").sum() if not v_df.empty else 0.0
    total_recebido = pd.to_numeric(v_df["Valor_Pago"], errors="coerce").sum() if not v_df.empty else 0.0
    total_a_receber = pd.to_numeric(v_df["Valor_Restante"], errors="coerce").sum() if not v_df.empty else 0.0
    total_custos = pd.to_numeric(c_df["Valor_Custo"], errors="coerce").sum() if not c_df.empty else 0.0
    lucro_liquido = faturamento_contratado - total_custos
    margem = (lucro_liquido / faturamento_contratado * 100) if faturamento_contratado > 0 else 0.0

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Faturamento (Líquido Agência)", f"R$ {faturamento_contratado:,.2f}")
    k2.metric("Já Recebido em Caixa", f"R$ {total_recebido:,.2f}")
    k3.metric("Falta Receber (Pendente)", f"R$ {total_a_receber:,.2f}")
    k4.metric("Custos Totais", f"R$ {total_custos:,.2f}")
    k5.metric("Lucro Real", f"R$ {lucro_liquido:,.2f}", f"{margem:.1f}% margem")

    st.divider()

    if not v_df.empty:
        paleta_divas = ["#F40B63", "#FF69B4", "#FFB6C1", "#C2064D", "#FF85A2"]

        g1, g2 = st.columns(2)
        with g1:
            fat_viagem = v_df.groupby("Nome_Viagem")["Valor_A_Pagar"].sum().reset_index()
            cust_viagem = c_df.groupby("Nome_Viagem")["Valor_Custo"].sum().reset_index() if not c_df.empty else pd.DataFrame(columns=["Nome_Viagem", "Valor_Custo"])
            comp_df = pd.merge(fat_viagem, cust_viagem, on="Nome_Viagem", how="left").fillna(0)
            comp_df["Lucro"] = comp_df["Valor_A_Pagar"] - comp_df["Valor_Custo"]

            fig_viagem = go.Figure(data=[
                go.Bar(name="Faturamento", x=comp_df["Nome_Viagem"], y=comp_df["Valor_A_Pagar"], marker_color="#F40B63"),
                go.Bar(name="Custos", x=comp_df["Nome_Viagem"], y=comp_df["Valor_Custo"], marker_color="#9E9E9E"),
                go.Bar(name="Lucro Líquido", x=comp_df["Nome_Viagem"], y=comp_df["Lucro"], marker_color="#00C853")
            ])
            fig_viagem.update_layout(title="Faturamento x Custos x Lucro por Viagem", barmode="group", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_viagem, use_container_width=True)

        with g2:
            v_df["Mes_Ano"] = pd.to_datetime(v_df["Data_Lancamento"], dayfirst=True, errors="coerce").dt.strftime("%Y-%m")
            mensal = v_df.groupby("Mes_Ano")["Valor_A_Pagar"].sum().reset_index().sort_values("Mes_Ano")
            fig_mes = px.area(mensal, x="Mes_Ano", y="Valor_A_Pagar", title="Evolução Mensal de Vendas", markers=True, color_discrete_sequence=["#F40B63"])
            fig_mes.update_layout(plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_mes, use_container_width=True)

        g3, g4, g5 = st.columns(3)
        with g3:
            cat_diva = v_df.groupby("Tipo_Diva")["Valor_A_Pagar"].sum().reset_index()
            fig_cat = px.pie(cat_diva, names="Tipo_Diva", values="Valor_A_Pagar", hole=0.45, title="Faturamento por Categoria de Diva", color_discrete_sequence=paleta_divas)
            st.plotly_chart(fig_cat, use_container_width=True)

        with g4:
            pag_df = v_df.groupby("Forma_Pagamento")["Valor_A_Pagar"].sum().reset_index()
            fig_pag = px.pie(pag_df, names="Forma_Pagamento", values="Valor_A_Pagar", hole=0.45, title="Formas de Pagamento", color_discrete_sequence=paleta_divas)
            st.plotly_chart(fig_pag, use_container_width=True)

        with g5:
            if not c_df.empty:
                cust_cat = c_df.groupby("Categoria_Custo")["Valor_Custo"].sum().reset_index()
                fig_cust = px.bar(cust_cat, x="Valor_Custo", y="Categoria_Custo", orientation="h", title="Distribuição de Custos", color_discrete_sequence=["#D90452"])
                fig_cust.update_layout(plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_cust, use_container_width=True)
            else:
                st.info("Nenhum custo lançado para o filtro selecionado.")

        st.subheader("Perfil Etário das Divas & Ocupação")
        p1, p2 = st.columns(2)
        with p1:
            v_df["Faixa_Etaria"] = v_df["Idade_Na_Viagem"].apply(faixa_etaria)
            idades_num = pd.to_numeric(v_df["Idade_Na_Viagem"], errors="coerce").dropna()
            if not idades_num.empty:
                ic1, ic2, ic3 = st.columns(3)
                ic1.metric("Idade Média", f"{idades_num.mean():.1f} anos")
                ic2.metric("Mais Jovem", f"{int(idades_num.min())} anos")
                ic3.metric("Mais Experiente", f"{int(idades_num.max())} anos")
            faixa_cnt = v_df["Faixa_Etaria"].value_counts().reset_index()
