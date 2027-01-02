import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date, datetime, timedelta
import gspread
from google.oauth2.service_account import Credentials
from fpdf import FPDF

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

def formata_brl(valor):
    try:
        v = float(valor)
        texto = f"{v:,.2f}"
        return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")
    except:
        return "R$ 0,00"

def para_float(serie):
    def converter(val):
        if pd.isna(val) or val == "":
            return 0.0
        if isinstance(val, (int, float)):
            return float(val)
        s = str(val).replace("R$", "").strip()
        if "," in s and "." in s:
            s = s.replace(".", "").replace(",", ".")
        elif "," in s:
            s = s.replace(",", ".")
        try:
            return float(s)
        except:
            return 0.0
    return serie.apply(converter)

def parse_data_sheets(valor):
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    s = str(valor).strip()
    if s == "" or s.lower() == "nan" or s.lower() == "none":
        return None
    try:
        num = float(s.replace(",", "."))
        if num > 1000:
            return (datetime(1899, 12, 30) + timedelta(days=num)).date()
    except:
        pass
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except:
            pass
    try:
        return pd.to_datetime(s, dayfirst=True).date()
    except:
        return None

def formatar_data_br(valor):
    dt = parse_data_sheets(valor)
    if dt:
        return dt.strftime("%d/%m/%Y")
    return str(valor)

def calcular_idade(data_nasc_val, data_ref_val=None):
    nasc = parse_data_sheets(data_nasc_val)
    if not nasc:
        return None
    ref = parse_data_sheets(data_ref_val) if data_ref_val else date.today()
    if not ref:
        ref = date.today()
    idade = ref.year - nasc.year - ((ref.month, ref.day) < (nasc.month, nasc.day))
    return idade if 0 <= idade <= 120 else None

def mes_aniversario(data_nasc_val):
    nasc = parse_data_sheets(data_nasc_val)
    return nasc.month if nasc else None

def faixa_etaria(idade):
    if pd.isna(idade) or str(idade).strip() == "":
        return "Não informada"
    try:
        idade = int(float(str(idade).replace(",", ".")))
    except:
        return "Não informada"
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

def gerar_pdf_mei(cnpj, razao_social, mes_nome, ano_str, sem_nf, com_nf, total_servicos, local_data, vendas_mes_df):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    def txt(t):
        return str(t).encode("latin-1", "replace").decode("latin-1")

    pdf.set_fill_color(244, 11, 99)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 11, txt("RELATÓRIO MENSAL DAS RECEITAS BRUTAS - MEI"), ln=True, align="C", fill=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 6, txt("Anexo Único da Resolução CGSN nº 140/2018 • Partiu Divas"), ln=True, align="C", fill=True)
    pdf.ln(5)

    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(45, 7, txt("CNPJ:"), border=1)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 7, txt(f" {cnpj}"), border=1, ln=True)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(45, 7, txt("Empreendedor(a):"), border=1)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 7, txt(f" {razao_social}"), border=1, ln=True)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(45, 7, txt("Período de Apuração:"), border=1)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 7, txt(f" {mes_nome} / {ano_str}"), border=1, ln=True)
    pdf.ln(6)

    pdf.set_fill_color(255, 230, 240)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 8, txt("RECEITA BRUTA MENSAL - PRESTAÇÃO DE SERVIÇOS (TURISMO / EXCURSÕES)"), border=1, ln=True, fill=True)

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(145, 8, txt("VII - Receita com prestação de serviços com dispensa de emissão de documento fiscal"), border=1)
    pdf.cell(0, 8, txt(formata_brl(sem_nf)), border=1, ln=True, align="R")

    pdf.cell(145, 8, txt("VIII - Receita com prestação de serviços com documento fiscal emitido"), border=1)
    pdf.cell(0, 8, txt(formata_brl(com_nf)), border=1, ln=True, align="R")

    pdf.set_font("Helvetica", "B", 10)
    pdf.set_fill_color(245, 245, 245)
    pdf.cell(145, 8, txt("IX - Total das receitas com prestação de serviços (VII + VIII)"), border=1, fill=True)
    pdf.cell(0, 8, txt(formata_brl(total_servicos)), border=1, ln=True, align="R", fill=True)
    pdf.ln(4)

    pdf.set_fill_color(255, 230, 240)
    pdf.cell(145, 9, txt("X - TOTAL GERAL DAS RECEITAS BRUTAS NO MÊS (III + VI + IX)"), border=1, fill=True)
    pdf.cell(0, 9, txt(formata_brl(total_servicos)), border=1, ln=True, align="R", fill=True)
    pdf.ln(8)

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(95, 7, txt(f"Local e Data: {local_data}"), border=0)
    pdf.cell(0, 7, txt("Assinatura do(a) Empresário(a): ___________________________"), border=0, ln=True, align="R")
    pdf.ln(8)

    if not vendas_mes_df.empty:
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(217, 4, 82)
        pdf.cell(0, 7, txt("Detalhamento de Conferência Interna (Parcelas/Recebimentos do Mês)"), ln=True)
        pdf.set_text_color(30, 30, 30)
        pdf.set_font("Helvetica", "B", 8)
        pdf.set_fill_color(240, 240, 240)
        pdf.cell(22, 6, txt("Data"), border=1, fill=True)
        pdf.cell(52, 6, txt("Cliente (Diva)"), border=1, fill=True)
        pdf.cell(48, 6, txt("Viagem"), border=1, fill=True)
        pdf.cell(38, 6, txt("Referência / Pag."), border=1, fill=True)
        pdf.cell(0, 6, txt("Valor"), border=1, ln=True, align="R", fill=True)

        pdf.set_font("Helvetica", "", 8)
        for _, row in vendas_mes_df.iterrows():
            pdf.cell(22, 6, txt(str(row["Data_Exibicao"])[:10]), border=1)
            pdf.cell(52, 6, txt(str(row["Nome_Diva"])[:27]), border=1)
            pdf.cell(48, 6, txt(str(row["Nome_Viagem"])[:24]), border=1)
            pdf.cell(38, 6, txt(str(row["Detalhe_Parcela"])[:20]), border=1)
            pdf.cell(0, 6, txt(formata_brl(row["Valor_Considerado"])), border=1, ln=True, align="R")

    return bytes(pdf.output())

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
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"], scopes=scopes
    )
    client = gspread.authorize(creds)
    return client.open("Partiu_Divas_Faturamento")

try:
    sheet = conectar_sheets()
except Exception as e:
    st.error(f"Erro ao conectar com o Google Sheets: {e}")
    st.stop()

@st.cache_data(ttl=60)
def carregar_todas_abas():
    dados = {}
    for nome_aba in ["Viagens", "Divas", "Vendas", "Custos"]:
        ws = sheet.worksheet(nome_aba)
        registros = ws.get_all_records(value_render_option="UNFORMATTED_VALUE")
        df = pd.DataFrame(registros)
        if not df.empty:
            df.columns = [str(c).strip() for c in df.columns]
        dados[nome_aba] = df
    return dados["Viagens"], dados["Divas"], dados["Vendas"], dados["Custos"]

def obter_limite_mei(ano_str):
    ano_int = int(float(str(ano_str)))
    if ano_int <= 2026:
        return 81000.0
    elif ano_int == 2027:
        return 110000.0
    else:
        return 140000.0

def extrair_valor_1_parcela(obs_str):
    s = str(obs_str)
    if "P1:" in s:
        try:
            parte = s.split("P1:")[1].split("|")[0].strip()
            return float(parte.replace(",", "."))
        except:
            return None
    return None

def extrair_recebimentos_mei(df_vendas_raw):
    registros = []
    if df_vendas_raw.empty:
        return pd.DataFrame()

    for _, r in df_vendas_raw.iterrows():
        status_str = str(r.get("Status", "")).strip()
        if status_str == "Cancelado/Reembolsado":
            continue

        val_apagar = para_float(pd.Series([r.get("Valor_A_Pagar", 0)])).iloc[0]
        val_pago = para_float(pd.Series([r.get("Valor_Pago", 0)])).iloc[0]
        forma = str(r.get("Forma_Pagamento", "")).strip()
        d1 = parse_data_sheets(r.get("Data_1_Pagamento"))
        d2 = parse_data_sheets(r.get("Data_Ultimo_Pagamento"))
        dlanc = parse_data_sheets(r.get("Data_Lancamento"))
        obs_str = str(r.get("O_Que_Melhorar", ""))

        if not d1:
            d1 = d2 if d2 else dlanc
        if not d2:
            d2 = d1

        nome_diva = str(r.get("Nome_Diva", "")).strip()
        nome_viagem = str(r.get("Nome_Viagem", "")).strip()

        # Caso 1: Parcelamento no Cartão de Crédito (2x ou 3x)
        if forma in ["Crédito 2x", "Crédito 3x"] and val_apagar > 0:
            num_parcelas = 2 if forma == "Crédito 2x" else 3
            valor_parcela = round(val_apagar / num_parcelas, 2)
            diferenca_centavos = round(val_apagar - (valor_parcela * num_parcelas), 2)
            base_dt = d1 if d1 else date.today()

            for p in range(num_parcelas):
                mes_total = base_dt.month - 1 + p
                ano_p = base_dt.year + (mes_total // 12)
                mes_p = (mes_total % 12) + 1
                dia_p = min(base_dt.day, 28)
                dt_parcela = date(ano_p, mes_p, dia_p)
                val_p = valor_parcela + (diferenca_centavos if p == num_parcelas - 1 else 0.0)
                registros.append({
                    "Data_Ref": dt_parcela,
                    "Data_Exibicao": dt_parcela.strftime("%d/%m/%Y"),
                    "Nome_Diva": nome_diva,
                    "Nome_Viagem": nome_viagem,
                    "Forma_Pagamento": forma,
                    "Detalhe_Parcela": f"Parcela {p+1}/{num_parcelas} ({forma})",
                    "Status": status_str,
                    "Valor_Considerado": val_p
                })

        # Caso 2: Pagamento em duas datas distintas (Sinal na Data 1 + Quitação na Data Último Pagamento)
        elif val_pago > 0 and d1 and d2 and (d1.year != d2.year or d1.month != d2.month):
            if status_str == "Sinal/Entrada" and val_pago < val_apagar:
                registros.append({
                    "Data_Ref": d1,
                    "Data_Exibicao": d1.strftime("%d/%m/%Y"),
                    "Nome_Diva": nome_diva,
                    "Nome_Viagem": nome_viagem,
                    "Forma_Pagamento": forma,
                    "Detalhe_Parcela": f"1ª Parte / Sinal ({forma})",
                    "Status": status_str,
                    "Valor_Considerado": val_pago
                })
            else:
                val_p1_exato = extrair_valor_1_parcela(obs_str)
                if val_p1_exato is not None and 0 < val_p1_exato < val_pago:
                    parte_1 = round(val_p1_exato, 2)
                    parte_2 = round(val_pago - parte_1, 2)
                else:
                    parte_1 = round(val_pago / 2.0, 2)
                    parte_2 = round(val_pago - parte_1, 2)

                registros.append({
                    "Data_Ref": d1,
                    "Data_Exibicao": d1.strftime("%d/%m/%Y"),
                    "Nome_Diva": nome_diva,
                    "Nome_Viagem": nome_viagem,
                    "Forma_Pagamento": forma,
                    "Detalhe_Parcela": f"1ª Parcela ({forma})",
                    "Status": status_str,
                    "Valor_Considerado": parte_1
                })
                registros.append({
                    "Data_Ref": d2,
                    "Data_Exibicao": d2.strftime("%d/%m/%Y"),
                    "Nome_Diva": nome_diva,
                    "Nome_Viagem": nome_viagem,
                    "Forma_Pagamento": forma,
                    "Detalhe_Parcela": f"2ª Parcela ({forma})",
                    "Status": status_str,
                    "Valor_Considerado": parte_2
                })

        # Caso 3: Pagamento único à vista (Pix ou Crédito 1x na mesma data)
        elif val_pago > 0 and d1:
            registros.append({
                "Data_Ref": d1,
                "Data_Exibicao": d1.strftime("%d/%m/%Y"),
                "Nome_Diva": nome_diva,
                "Nome_Viagem": nome_viagem,
                "Forma_Pagamento": forma,
                "Detalhe_Parcela": f"À vista ({forma})",
                "Status": status_str,
                "Valor_Considerado": val_pago
            })

    return pd.DataFrame(registros)

col_logo, col_titulo = st.columns([1, 4])
with col_logo:
    try:
        st.image("logo.png", width=150)
    except:
        st.markdown("## 💖 Partiu Divas")
with col_titulo:
    st.title("Painel de Faturamento, Custos & BI")
    st.caption("Gestão exclusiva Partiu Divas • Dados protegidos")

try:
    df_viagens, df_divas, df_vendas, df_custos = carregar_todas_abas()
except Exception as e:
    st.error(f"Erro ao ler as abas da planilha: {e}")
    st.stop()

STATUS_VIAJOU_DE_FATO = ["Pago", "Sinal/Entrada", "Pendente"]

aba_bi, aba_venda, aba_custo, aba_cadastros, aba_mei, aba_feedback = st.tabs([
    "📊 Dashboard Power BI",
    "💸 Nova Venda / Pagamento",
    "🧾 Lançar Custos",
    "👯‍♀️ Viagens & Divas",
    "📄 Relatório Mensal MEI",
    "⭐ Pós-Viagem / Edição"
])

# ==============================================================================
# ABA 1: DASHBOARD ESTILO POWER BI
# ==============================================================================
with aba_bi:
    st.subheader("Filtros de Análise")
    f_col1, f_col2 = st.columns(2)
    
    anos_lista = []
    if not df_vendas.empty and "Ano" in df_vendas.columns:
        for a in df_vendas["Ano"].dropna().tolist():
            s_a = str(a).strip()
            if s_a != "":
                try:
                    anos_lista.append(str(int(float(s_a))))
                except:
                    anos_lista.append(s_a)
    anos_disponiveis = sorted(list(set(anos_lista + [str(date.today().year)])), reverse=True)

    with f_col1:
        ano_sel = st.selectbox("Selecione o Ano:", ["Todos"] + anos_disponiveis)
    
    viagens_filtradas_lista = df_viagens["Nome_Viagem"].astype(str).str.strip().unique().tolist() if (not df_viagens.empty and "Nome_Viagem" in df_viagens.columns) else []
    with f_col2:
        viagem_sel = st.selectbox("Selecione a Viagem:", ["Todas"] + viagens_filtradas_lista)

    v_df = df_vendas.copy()
    c_df = df_custos.copy()
    vg_df = df_viagens.copy()

    if not v_df.empty:
        v_df["Valor_Passagem"] = para_float(v_df["Valor_Passagem"])
        v_df["Desconto"] = para_float(v_df["Desconto"])
        v_df["Valor_A_Pagar"] = para_float(v_df["Valor_A_Pagar"])
        v_df["Valor_Pago"] = para_float(v_df["Valor_Pago"])
        v_df["Valor_Restante"] = para_float(v_df["Valor_Restante"])
        v_df["Ano_Limpo"] = v_df["Ano"].apply(lambda x: str(int(float(str(x)))) if str(x).strip() != "" else "")
        v_df["Status_Limpo"] = v_df["Status"].astype(str).str.strip()

        v_df = v_df[v_df["Status_Limpo"] != "Cancelado/Reembolsado"]
        if ano_sel != "Todos":
            v_df = v_df[v_df["Ano_Limpo"] == ano_sel]
        if viagem_sel != "Todas":
            v_df = v_df[v_df["Nome_Viagem"].astype(str).str.strip() == viagem_sel]

    if not c_df.empty:
        c_df["Valor_Custo"] = para_float(c_df["Valor_Custo"])
        c_df["Ano_Limpo"] = c_df["Ano"].apply(lambda x: str(int(float(str(x)))) if str(x).strip() != "" else "")
        if ano_sel != "Todos":
            c_df = c_df[c_df["Ano_Limpo"] == ano_sel]
        if viagem_sel != "Todas":
            c_df = c_df[c_df["Nome_Viagem"].astype(str).str.strip() == viagem_sel]

    if not vg_df.empty:
        vg_df["Ano_Limpo"] = vg_df["Ano"].apply(lambda x: str(int(float(str(x)))) if str(x).strip() != "" else "")
        if ano_sel != "Todos":
            vg_df = vg_df[vg_df["Ano_Limpo"] == ano_sel]
        if viagem_sel != "Todas":
            vg_df = vg_df[vg_df["Nome_Viagem"].astype(str).str.strip() == viagem_sel]

    faturamento_contratado = v_df["Valor_A_Pagar"].sum() if not v_df.empty else 0.0
    total_recebido = v_df["Valor_Pago"].sum() if not v_df.empty else 0.0
    total_a_receber = v_df["Valor_Restante"].sum() if not v_df.empty else 0.0
    total_custos = c_df["Valor_Custo"].sum() if not c_df.empty else 0.0
    lucro_liquido = faturamento_contratado - total_custos
    margem = (lucro_liquido / faturamento_contratado * 100) if faturamento_contratado > 0 else 0.0

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Faturamento (Líquido Agência)", formata_brl(faturamento_contratado))
    k2.metric("Já Recebido em Caixa", formata_brl(total_recebido))
    k3.metric("Falta Receber (Pendente)", formata_brl(total_a_receber))
    k4.metric("Custos Totais", formata_brl(total_custos))
    k5.metric("Lucro Real", formata_brl(lucro_liquido), f"{margem:.1f}% margem")

    if ano_sel != "Todos" and viagem_sel == "Todas":
        limite_mei = obter_limite_mei(ano_sel)
        perc_mei = min(faturamento_contratado / limite_mei, 1.0)
        restante_mei = max(limite_mei - faturamento_contratado, 0.0)
        st.markdown(f"**Controle Limite Anual MEI ({ano_sel}):** {formata_brl(faturamento_contratado)} de {formata_brl(limite_mei)} ({perc_mei*100:.1f}%) • Margem disponível: {formata_brl(restante_mei)}")
        st.progress(perc_mei)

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
            v_df["Data_Parsed"] = v_df["Data_Lancamento"].apply(parse_data_sheets)
            v_df["Mes_Ano"] = v_df["Data_Parsed"].apply(lambda d: d.strftime("%Y-%m") if d else "Sem Data")
            mensal = v_df[v_df["Mes_Ano"] != "Sem Data"].groupby("Mes_Ano")["Valor_A_Pagar"].sum().reset_index().sort_values("Mes_Ano")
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

        st.subheader("Perfil Etário das Divas (Que Viajaram) & Ocupação")
        v_viajaram = v_df[v_df["Status_Limpo"].isin(STATUS_VIAJOU_DE_FATO)].copy()

        p1, p2 = st.columns(2)
        with p1:
            if not v_viajaram.empty:
                v_viajaram["Faixa_Etaria"] = v_viajaram["Idade_Na_Viagem"].apply(faixa_etaria)
                idades_num = pd.to_numeric(v_viajaram["Idade_Na_Viagem"], errors="coerce").dropna()
                if not idades_num.empty:
                    ic1, ic2, ic3 = st.columns(3)
                    ic1.metric("Idade Média", f"{idades_num.mean():.1f} anos")
                    ic2.metric("Mais Jovem", f"{int(idades_num.min())} anos")
                    ic3.metric("Mais Experiente", f"{int(idades_num.max())} anos")
                faixa_cnt = v_viajaram["Faixa_Etaria"].value_counts().reset_index()
                faixa_cnt.columns = ["Faixa Etária", "Quantidade"]
                fig_idade = px.bar(faixa_cnt, x="Faixa Etária", y="Quantidade", title="Público por Margem de Idade", color_discrete_sequence=["#F40B63"])
                fig_idade.update_layout(plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_idade, use_container_width=True)
            else:
                st.info("Nenhuma Diva embarcada neste filtro ainda.")

        with p2:
            if not vg_df.empty:
                ocup = v_viajaram.groupby("Nome_Viagem").size().reset_index(name="Assentos_Ocupados")
                ocup_df = pd.merge(vg_df[["Nome_Viagem", "Capacidade_Vagas"]], ocup, on="Nome_Viagem", how="left").fillna(0)
                ocup_df["Ocupacao_%"] = (ocup_df["Assentos_Ocupados"] / pd.to_numeric(ocup_df["Capacidade_Vagas"], errors="coerce") * 100).round(1)
                st.write("**Ocupação Real de Assentos por Viagem:**")
                st.dataframe(ocup_df, use_container_width=True, hide_index=True)

        st.subheader("Detalhamento das Divas no Filtro Atual")
        cols_mostrar = ["Nome_Diva", "Nome_Viagem", "Idade_Na_Viagem", "Tipo_Diva", "Valor_A_Pagar", "Valor_Pago", "Valor_Restante", "Forma_Pagamento", "Status"]
        df_exibir = v_df[cols_mostrar].copy()
        for c_mon in ["Valor_A_Pagar", "Valor_Pago", "Valor_Restante"]:
            df_exibir[c_mon] = df_exibir[c_mon].apply(formata_brl)
        st.dataframe(df_exibir, use_container_width=True, hide_index=True)
    else:
        st.info("Ainda não há vendas registradas para exibir os gráficos.")

# ==============================================================================
# ABA 2: LANÇAMENTO PRÁTICO DE VENDAS
# ==============================================================================
with aba_venda:
    st.subheader("Registrar Reserva / Pagamento (Preenchimento Rápido)")
    if df_viagens.empty or df_divas.empty:
        st.warning("Cadastre pelo menos uma Viagem e uma Diva na aba 'Viagens & Divas' antes de lançar uma venda.")
    else:
        col_v1, col_v2 = st.columns(2)
        with col_v1:
            viagem_escolhida = st.selectbox("Viagem:", df_viagens["Nome_Viagem"].tolist())
            info_viagem = df_viagens[df_viagens["Nome_Viagem"] == viagem_escolhida].iloc[0]
            ano_viagem = int(float(str(info_viagem["Ano"])))
            mes_viagem = int(float(str(info_viagem["Mes"])))
            data_viagem_ref = info_viagem["Data_Viagem"]
            valor_base = para_float(pd.Series([info_viagem["Valor_Base_Passagem"]])).iloc[0]

            diva_escolhida = st.selectbox("Selecione a Diva:", df_divas["Nome"].tolist())
            info_diva = df_divas[df_divas["Nome"] == diva_escolhida].iloc[0]
            idade_calc = calcular_idade(info_diva["Data_Nascimento"], data_viagem_ref)
            mes_nasc = mes_aniversario(info_diva["Data_Nascimento"])

            ja_viajou = False
            if not df_vendas.empty:
                hist_diva = df_vendas[
                    (df_vendas["Nome_Diva"].astype(str).str.strip() == str(diva_escolhida).strip()) &
                    (df_vendas["Status"].astype(str).str.strip().isin(STATUS_VIAJOU_DE_FATO))
                ]
                ja_viajou = len(hist_diva) > 0

            eh_aniversariante = (mes_nasc == mes_viagem) if mes_nasc else False

            if eh_aniversariante:
                idx_cat = 2
                st.success("🎂 Aniversariante do mês da viagem detectada automaticamente!")
            elif ja_viajou:
                idx_cat = 1
                st.info("💎 Diva VIP detectada (já embarcou antes com a Partiu Divas)!")
            else:
                idx_cat = 0

            tipo_diva = st.selectbox(
                "Categoria da Diva:",
                ["Diva Comum", "Diva VIP", "Diva Aniversariante", "Diva Desconto Exclusivo"],
                index=idx_cat
            )

        with col_v2:
            status_opcoes = ["Pago", "Sinal/Entrada", "Pendente", "Desistência (Sinal Retido)", "Cancelado/Reembolsado"]
            status_pag = st.selectbox("Situação / Status da Reserva:", status_opcoes)

            valor_passagem = st.number_input("Valor da Passagem (R$):", value=float(valor_base), step=10.0)
            desconto = st.number_input("Desconto (R$):", value=0.0, step=10.0)

            forma_pag = st.selectbox("Forma de Pagamento:", ["Pix", "Crédito 1x", "Crédito 2x", "Crédito 3x"])
            taxa_repassada = st.number_input("Taxa Bancária Repassada à Cliente (R$):", value=0.0, step=5.0)
            valor_pago = st.number_input("Valor Total Já Pago (R$):", value=float(max(valor_passagem - desconto, 0.0)), step=10.0)

            if status_pag == "Desistência (Sinal Retido)":
                valor_a_pagar = valor_pago
                valor_restante = 0.0
                st.warning(f"⚠️ **Desistência registrada:** Fica no caixa da agência **{formata_brl(valor_pago)}** (sem saldo restante, sem ocupar vaga e sem contar como VIP).")
            elif status_pag == "Cancelado/Reembolsado":
                valor_a_pagar = 0.0
                valor_restante = 0.0
                st.error("❌ **Cancelado/Reembolsado:** Não entra no faturamento nem ocupa vaga.")
            else:
                valor_a_pagar = max(valor_passagem - desconto, 0.0)
                valor_restante = max(valor_a_pagar - valor_pago, 0.0)
                st.info(f"**Valor Final da Agência:** {formata_brl(valor_a_pagar)} | **Restante:** {formata_brl(valor_restante)} | **Idade:** {idade_calc if idade_calc is not None else 'N/D'} anos")

        c_d1, c_d2 = st.columns(2)
        with c_d1:
            data_1_pag = st.date_input("Data 1º Pagamento:", value=date.today(), format="DD/MM/YYYY")
        with c_d2:
            data_ult_pag = st.date_input("Data Último Pagamento:", value=date.today(), format="DD/MM/YYYY")

        valor_1_parcela = 0.0
        if (data_1_pag.year != data_ult_pag.year or data_1_pag.month != data_ult_pag.month) and valor_pago > 0 and status_pag == "Pago":
            valor_1_parcela = st.number_input(
                f"Quanto ela pagou na 1ª parcela ({data_1_pag.strftime('%m/%Y')})? (O restante vai automático para {data_ult_pag.strftime('%m/%Y')} no MEI):",
                min_value=0.0,
                max_value=float(valor_pago),
                value=round(float(valor_pago) / 2.0, 2),
                step=5.0
            )
            st.caption(f"Divisão no MEI: **{formata_brl(valor_1_parcela)}** em {data_1_pag.strftime('%m/%Y')} + **{formata_brl(valor_pago - valor_1_parcela)}** em {data_ult_pag.strftime('%m/%Y')}.")

        if st.button("💾 Salvar Venda", use_container_width=True):
            ws_vendas = sheet.worksheet("Vendas")
            novo_id = len(df_vendas) + 1
            obs_parts = []
            if status_pag == "Desistência (Sinal Retido)":
                obs_parts.append("Desistência - não viajou (sinal retido)")
            if valor_1_parcela > 0:
                obs_parts.append(f"P1:{round(float(valor_1_parcela), 2)}")
            obs_inicial = " | ".join(obs_parts)

            nova_linha = [
                novo_id,
                date.today().strftime("%d/%m/%Y"),
                int(ano_viagem),
                viagem_escolhida,
                diva_escolhida,
                int(idade_calc) if idade_calc is not None else "",
                tipo_diva,
                round(float(valor_passagem), 2),
                round(float(desconto), 2),
                round(float(valor_a_pagar), 2),
                round(float(valor_pago), 2),
                round(float(valor_restante), 2),
                forma_pag,
                round(float(taxa_repassada), 2),
                data_1_pag.strftime("%d/%m/%Y"),
                data_ult_pag.strftime("%d/%m/%Y"),
                status_pag,
                "", "", obs_inicial
            ]
            ws_vendas.append_row(nova_linha, value_input_option="RAW")
            st.cache_data.clear()
            st.success(f"Registro de {diva_escolhida} salvo com sucesso!")
            st.rerun()

# ==============================================================================
# ABA 3: LANÇAMENTO DE CUSTOS
# ==============================================================================
with aba_custo:
    st.subheader("Registrar Custos da Viagem")
    if df_viagens.empty:
        st.warning("Cadastre uma viagem primeiro.")
    else:
        with st.form("form_custo"):
            cc1, cc2 = st.columns(2)
            with cc1:
                viagem_c = st.selectbox("Viagem:", df_viagens["Nome_Viagem"].tolist())
                ano_c = int(float(str(df_viagens[df_viagens["Nome_Viagem"] == viagem_c].iloc[0]["Ano"])))
                cat_custo = st.selectbox("Categoria do Custo:", ["Guia", "Alimentação", "Viagem de campo", "Transporte", "Ingressos", "Outros"])
            with cc2:
                desc_custo = st.text_input("Descrição (ex: Ônibus 46 lugares, Almoço grupo):")
                val_custo = st.number_input("Valor do Custo (R$):", min_value=0.0, step=10.0)
                data_custo = st.date_input("Data do Pagamento:", value=date.today(), format="DD/MM/YYYY")

            if st.form_submit_button("💾 Salvar Custo"):
                ws_custos = sheet.worksheet("Custos")
                novo_id_c = len(df_custos) + 1
                ws_custos.append_row([
                    novo_id_c,
                    data_custo.strftime("%d/%m/%Y"),
                    int(ano_c),
                    viagem_c,
                    cat_custo,
                    desc_custo,
                    round(float(val_custo), 2)
                ], value_input_option="RAW")
                st.cache_data.clear()
                st.success("Custo adicionado com sucesso!")
                st.rerun()

# ==============================================================================
# ABA 4: CADASTRO ÚNICO DE VIAGENS E DIVAS
# ==============================================================================
with aba_cadastros:
    col_cad1, col_cad2 = st.columns(2)
    with col_cad1:
        st.subheader("Cadastrar Nova Viagem")
        with st.form("form_viagem"):
            nome_v = st.text_input("Nome da Viagem (ex: Arraial do Cabo - Março):")
            data_v = st.date_input("Data da Viagem:", format="DD/MM/YYYY")
            vagas_v = st.number_input("Capacidade de Vagas:", min_value=1, value=20)
            valor_v = st.number_input("Valor Base da Passagem (R$):", min_value=0.0, step=10.0)
            if st.form_submit_button("➕ Cadastrar Viagem"):
                ws_v = sheet.worksheet("Viagens")
                ws_v.append_row([
                    len(df_viagens) + 1,
                    int(data_v.year),
                    int(data_v.month),
                    nome_v,
                    data_v.strftime("%d/%m/%Y"),
                    int(vagas_v),
                    round(float(valor_v), 2)
                ], value_input_option="RAW")
                st.cache_data.clear()
                st.success("Viagem cadastrada!")
                st.rerun()

    with col_cad2:
        st.subheader("Cadastrar Nova Diva (Cadastro Único)")
        with st.form("form_diva"):
            nome_d = st.text_input("Nome Completo:")
            nasc_d = st.date_input("Data de Nascimento (DD/MM/AAAA):", min_value=date(1930, 1, 1), max_value=date.today(), format="DD/MM/YYYY")
            contato_d = st.text_input("WhatsApp / Contato:")
            if st.form_submit_button("➕ Cadastrar Diva"):
                ws_d = sheet.worksheet("Divas")
                ws_d.append_row([
                    len(df_divas) + 1,
                    nome_d,
                    nasc_d.strftime("%d/%m/%Y"),
                    contato_d
                ], value_input_option="RAW")
                st.cache_data.clear()
                st.success("Diva cadastrada na base!")
                st.rerun()

    if not df_divas.empty:
        st.divider()
        st.subheader("Divas Cadastradas na Base")
        df_divas_view = df_divas.copy()
        df_divas_view["Data_Nascimento"] = df_divas_view["Data_Nascimento"].apply(formatar_data_br)
        df_divas_view["Idade_Atual"] = df_divas["Data_Nascimento"].apply(lambda x: calcular_idade(x))
        st.dataframe(df_divas_view, use_container_width=True, hide_index=True)

# ==============================================================================
# ABA 5: RELATÓRIO MENSAL MEI (COM SEPARAÇÃO AUTOMÁTICA DE PARCELAS POR MÊS)
# ==============================================================================
with aba_mei:
    st.subheader("Gerador de Relatório Mensal de Receitas Brutas - MEI")
    st.caption("Apuração mensal separando cada parcela no seu respectivo mês de pagamento/vencimento.")

    meses_nomes = {
        1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
        5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
        9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"
    }

    df_parcelas_mei = extrair_recebimentos_mei(df_vendas)

    anos_mei_lista = anos_disponiveis.copy()
    if not df_parcelas_mei.empty:
        anos_parcelas = [str(d.year) for d in df_parcelas_mei["Data_Ref"].dropna()]
        anos_mei_lista = sorted(list(set(anos_mei_lista + anos_parcelas)), reverse=True)

    m_col1, m_col2 = st.columns(2)
    with m_col1:
        ano_mei_sel = st.selectbox("Ano de Apuração:", anos_mei_lista, key="ano_mei")
    with m_col2:
        mes_mei_num = st.selectbox("Mês de Apuração:", list(meses_nomes.keys()), format_func=lambda m: meses_nomes[m], index=date.today().month - 1)

    d_col1, d_col2, d_col3 = st.columns(3)
    with d_col1:
        cnpj_mei = st.text_input("CNPJ da Partiu Divas:", placeholder="00.000.000/0001-00")
    with d_col2:
        razao_mei = st.text_input("Nome Empresarial / Titular MEI:", value="Partiu Divas")
    with d_col3:
        local_data_mei = st.text_input("Local e Data de Emissão:", value=f"Sorocaba - SP, {date.today().strftime('%d/%m/%Y')}")

    vendas_mes = pd.DataFrame()
    total_mes_mei = 0.0

    if not df_parcelas_mei.empty:
        vendas_mes = df_parcelas_mei[
            df_parcelas_mei["Data_Ref"].apply(lambda d: str(d.year) == str(ano_mei_sel) and d.month == mes_mei_num)
        ].copy()
        if not vendas_mes.empty:
            vendas_mes = vendas_mes.sort_values("Data_Ref")
            total_mes_mei = vendas_mes["Valor_Considerado"].sum()

    st.divider()

    valor_com_nf = st.number_input(
        "Quanto desse valor teve Nota Fiscal emitida (R$)? (Deixe 0 se não emitiu NF para pessoa física):",
        min_value=0.0,
        max_value=float(total_mes_mei) if total_mes_mei > 0 else 0.0,
        value=0.0,
        step=10.0
    )
    valor_sem_nf = max(total_mes_mei - valor_com_nf, 0.0)

    mc1, mc2, mc3 = st.columns(3)
    mc1.metric(f"Receita Bruta ({meses_nomes[mes_mei_num]}/{ano_mei_sel})", formata_brl(total_mes_mei))
    mc2.metric("Serviços sem Nota Fiscal (Item VII)", formata_brl(valor_sem_nf))
    mc3.metric("Serviços com Nota Fiscal (Item VIII)", formata_brl(valor_com_nf))

    if not vendas_mes.empty:
        st.write("**Parcelas / Recebimentos incluídos neste mês:**")
        df_mei_view = vendas_mes[["Data_Exibicao", "Nome_Diva", "Nome_Viagem", "Detalhe_Parcela", "Status", "Valor_Considerado"]].copy()
        df_mei_view.columns = ["Data", "Diva", "Viagem", "Parcela / Forma", "Status", "Valor no Mês"]
        df_mei_view["Valor no Mês"] = df_mei_view["Valor no Mês"].apply(formata_brl)
        st.dataframe(df_mei_view, use_container_width=True, hide_index=True)
    else:
        st.info(f"Nenhuma parcela ou recebimento encontrado para {meses_nomes[mes_mei_num]}/{ano_mei_sel}.")

    pdf_bytes = gerar_pdf_mei(
        cnpj=cnpj_mei if cnpj_mei.strip() else "Não informado",
        razao_social=razao_mei,
        mes_nome=meses_nomes[mes_mei_num],
        ano_str=ano_mei_sel,
        sem_nf=valor_sem_nf,
        com_nf=valor_com_nf,
        total_servicos=total_mes_mei,
        local_data=local_data_mei,
        vendas_mes_df=vendas_mes
    )

    nome_arquivo_pdf = f"Relatorio_MEI_PartiuDivas_{meses_nomes[mes_mei_num]}_{ano_mei_sel}.pdf"
    st.download_button(
        label=f"📥 Baixar Relatório Oficial MEI ({meses_nomes[mes_mei_num]}/{ano_mei_sel}) em PDF",
        data=pdf_bytes,
        file_name=nome_arquivo_pdf,
        mime="application/pdf",
        use_container_width=True
    )

# ==============================================================================
# ABA 6: PÓS-VIAGEM (FEEDBACK), BAIXA DE PAGAMENTOS, DESISTÊNCIA E EDIÇÃO
# ==============================================================================
with aba_feedback:
    st.subheader("Atualizar Pagamento, Registrar Desistência ou Feedback")
    if df_vendas.empty:
        st.info("Nenhuma venda registrada ainda.")
    else:
        st.dataframe(
            df_vendas[["ID_Venda", "Nome_Viagem", "Nome_Diva", "Valor_Pago", "Valor_Restante", "Status", "Nota_Feedback", "Viajaria_Novamente", "O_Que_Melhorar"]],
            use_container_width=True,
            hide_index=True
        )
        with st.form("form_fb"):
            id_venda_fb = st.selectbox("Selecione o ID da Venda:", df_vendas["ID_Venda"].tolist())
            novo_status_fb = st.selectbox(
                "Alterar Status (deixe 'Manter atual' se não mudou):",
                ["Manter atual", "Pago", "Sinal/Entrada", "Pendente", "Desistência (Sinal Retido)", "Cancelado/Reembolsado"]
            )
            novo_valor_pago = st.number_input("Atualizar Valor Total Pago (deixe 0 para não alterar):", min_value=0.0, step=10.0)
            data_ult_fb = st.date_input("Data do Último Pagamento:", value=date.today(), format="DD/MM/YYYY")
            nota_fb = st.slider("Nota do Feedback (1 a 5):", 1, 5, 5)
            viajaria_nov = st.selectbox("Viajaria Novamente?", ["Sim", "Não", "Talvez"])
            melhorar = st.text_area("O que podemos melhorar?")

            if st.form_submit_button("✅ Atualizar Registro"):
                ws_vendas = sheet.worksheet("Vendas")
                row_idx = int(df_vendas[df_vendas["ID_Venda"] == id_venda_fb].index[0]) + 2
                linha_atual = df_vendas[df_vendas["ID_Venda"] == id_venda_fb].iloc[0]

                val_pago_anterior = para_float(pd.Series([linha_atual["Valor_Pago"]])).iloc[0]
                val_pago_final = float(novo_valor_pago) if novo_valor_pago > 0 else val_pago_anterior
                val_apagar_atual = para_float(pd.Series([linha_atual["Valor_A_Pagar"]])).iloc[0]
                status_atual_str = str(linha_atual["Status"]).strip()
                obs_atual_str = str(linha_atual.get("O_Que_Melhorar", "")).strip()

                status_final = status_atual_str if novo_status_fb == "Manter atual" else novo_status_fb

                if status_final == "Desistência (Sinal Retido)":
                    ws_vendas.update_cell(row_idx, 10, round(val_pago_final, 2))
                    ws_vendas.update_cell(row_idx, 11, round(val_pago_final, 2))
                    ws_vendas.update_cell(row_idx, 12, 0.0)
                    ws_vendas.update_cell(row_idx, 17, status_final)
                elif status_final == "Cancelado/Reembolsado":
                    ws_vendas.update_cell(row_idx, 10, 0.0)
                    ws_vendas.update_cell(row_idx, 12, 0.0)
                    ws_vendas.update_cell(row_idx, 17, status_final)
                elif novo_valor_pago > 0:
                    restante = max(val_apagar_atual - val_pago_final, 0.0)
                    st_calc = "Pago" if restante == 0 else "Sinal/Entrada"
                    ws_vendas.update_cell(row_idx, 11, round(val_pago_final, 2))
                    ws_vendas.update_cell(row_idx, 12, round(restante, 2))
                    ws_vendas.update_cell(row_idx, 16, data_ult_fb.strftime("%d/%m/%Y"))
                    ws_vendas.update_cell(row_idx, 17, st_calc)
                    if val_pago_anterior > 0 and val_pago_anterior < val_pago_final and "P1:" not in obs_atual_str:
                        melhorar = f"P1:{round(val_pago_anterior, 2)} | {melhorar}".strip(" |")
                elif novo_status_fb != "Manter atual":
                    ws_vendas.update_cell(row_idx, 17, status_final)

                ws_vendas.update_cell(row_idx, 18, nota_fb)
                ws_vendas.update_cell(row_idx, 19, viajaria_nov)
                if melhorar != "":
                    ws_vendas.update_cell(row_idx, 20, melhorar)
                st.cache_data.clear()
                st.success("Dados atualizados com sucesso!")
                st.rerun()

    st.divider()
    st.subheader("Corrigir Data de Nascimento ou Excluir Registro")
    e_col1, e_col2 = st.columns(2)
    with e_col1:
        if not df_divas.empty:
            with st.form("form_edit_diva"):
                st.write("**Corrigir Data de Nascimento de uma Diva:**")
                diva_edit = st.selectbox("Escolha a Diva:", df_divas["Nome"].tolist())
                nova_nasc = st.date_input("Nova Data de Nascimento (DD/MM/AAAA):", min_value=date(1930, 1, 1), max_value=date.today(), format="DD/MM/YYYY")
                if st.form_submit_button("✏️ Salvar Nova Data"):
                    ws_d = sheet.worksheet("Divas")
                    r_idx = int(df_divas[df_divas["Nome"] == diva_edit].index[0]) + 2
                    ws_d.update_cell(r_idx, 3, nova_nasc.strftime("%d/%m/%Y"))
                    st.cache_data.clear()
                    st.success(f"Data de nascimento de {diva_edit} atualizada!")
                    st.rerun()

    with e_col2:
        st.write("**Excluir um Registro Errado:**")
        tipo_exc = st.selectbox("O que deseja excluir?", ["Uma Venda", "Uma Diva", "Uma Viagem", "Um Custo"])
        if tipo_exc == "Uma Venda" and not df_vendas.empty:
            opcoes = [f"{r['ID_Venda']} - {r['Nome_Diva']} ({r['Nome_Viagem']})" for _, r in df_vendas.iterrows()]
            sel_exc = st.selectbox("Selecione a Venda:", opcoes)
            if st.button("🗑️ Excluir Venda Selecionada"):
                id_del = int(sel_exc.split(" - ")[0])
                r_idx = int(df_vendas[df_vendas["ID_Venda"] == id_del].index[0]) + 2
                sheet.worksheet("Vendas").delete_rows(r_idx)
                st.cache_data.clear()
                st.success("Venda excluída!")
                st.rerun()
        elif tipo_exc == "Uma Diva" and not df_divas.empty:
            sel_exc = st.selectbox("Selecione a Diva:", df_divas["Nome"].tolist())
            if st.button("🗑️ Excluir Diva Selecionada"):
                r_idx = int(df_divas[df_divas["Nome"] == sel_exc].index[0]) + 2
                sheet.worksheet("Divas").delete_rows(r_idx)
                st.cache_data.clear()
                st.success("Diva excluída!")
                st.rerun()
        elif tipo_exc == "Uma Viagem" and not df_viagens.empty:
            sel_exc = st.selectbox("Selecione a Viagem:", df_viagens["Nome_Viagem"].tolist())
            if st.button("🗑️ Excluir Viagem Selecionada"):
                r_idx = int(df_viagens[df_viagens["Nome_Viagem"] == sel_exc].index[0]) + 2
                sheet.worksheet("Viagens").delete_rows(r_idx)
                st.cache_data.clear()
                st.success("Viagem excluída!")
                st.rerun()
        elif tipo_exc == "Um Custo" and not df_custos.empty:
            opcoes = [f"{r['ID_Custo']} - {r['Categoria_Custo']} ({r['Nome_Viagem']})" for _, r in df_custos.iterrows()]
            sel_exc = st.selectbox("Selecione o Custo:", opcoes)
            if st.button("🗑️ Excluir Custo Selecionado"):
                id_del = int(sel_exc.split(" - ")[0])
                r_idx = int(df_custos[df_custos["ID_Custo"] == id_del].index[0]) + 2
                sheet.worksheet("Custos").delete_rows(r_idx)
                st.cache_data.clear()
                st.success("Custo excluído!")
                st.rerun()
