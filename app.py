import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from datetime import datetime

# Configuração da página
st.set_page_config(page_title="Finanças Web Local", layout="wide")

# --- BANCO DE DADOS ---
def init_db():
    conn = sqlite3.connect("financas_web.db")
    conn.execute('''CREATE TABLE IF NOT EXISTS transacoes 
                    (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    data TEXT, tipo TEXT, categoria TEXT, valor REAL)''')
    conn.commit()
    return conn

conn = init_db()

# --- SIDEBAR: ENTRADA DE DADOS ---
st.sidebar.header("📥 Novo Lançamento")
with st.sidebar.form("form_transacao", clear_on_submit=True):
    data = st.date_input("Data", datetime.now())
    tipo = st.selectbox("Tipo", ["Recebido", "Gasto"])
    categoria = st.selectbox("Categoria", ["Salário", "Comida", "Lazer", "Aluguel", "Transporte", "Outros"])
    valor = st.number_input("Valor (R$)", min_value=0.0, step=0.01)
    enviar = st.form_submit_button("Salvar Registro")

    if enviar:
        conn.execute("INSERT INTO transacoes (data, tipo, categoria, valor) VALUES (?, ?, ?, ?)",
                     (data.strftime("%Y-%m-%d"), tipo, categoria, valor))
        conn.commit()
        st.success("Registrado!")

# --- DASHBOARD PRINCIPAL ---
st.title("📊 Gestão Financeira Inteligente")

# Carregar dados
df = pd.read_sql_query("SELECT * FROM transacoes", conn)

if not df.empty:
    # KPIs no topo
    receita = df[df['tipo'] == 'Recebido']['valor'].sum()
    gastos = df[df['tipo'] == 'Gasto']['valor'].sum()
    saldo = receita - gastos

    col1, col2, col3 = st.columns(3)
    col1.metric("Recebidos", f"R$ {receita:,.2f}")
    col2.metric("Gastos", f"R$ {gastos:,.2f}", delta=f"-{gastos:,.2f}", delta_color="inverse")
    col3.metric("Saldo Atual", f"R$ {saldo:,.2f}")

    st.markdown("---")

    # Gráficos em Colunas
    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Distribuição de Gastos")
        df_gastos = df[df['tipo'] == 'Gasto']
        if not df_gastos.empty:
            fig_pizza = px.pie(df_gastos, values='valor', names='categoria', hole=0.4,
                             color_discrete_sequence=px.colors.sequential.RdBu)
            st.plotly_chart(fig_pizza, use_container_width=True)
        else:
            st.info("Sem gastos para exibir.")

    with c2:
        st.subheader("Evolução Mensal")
        df['data'] = pd.to_datetime(df['data'])
        df_timeline = df.groupby(['data', 'tipo'])['valor'].sum().reset_index()
        fig_linha = px.line(df_timeline, x='data', y='valor', color='tipo', markers=True,
                           color_discrete_map={'Recebido': 'green', 'Gasto': 'red'})
    st.plotly_chart(fig_linha, use_container_width=True)

    # --- FUNÇÃO PARA APAGAR REGISTROS ---
    st.subheader("📑 Histórico e Gerenciamento")
    
    col_tabela, col_delete = st.columns([3, 1])

    with col_tabela:
        # Exibe a tabela formatada
        st.dataframe(df.sort_values(by='id', ascending=False), use_container_width=True, hide_index=True)

    with col_delete:
        st.write("🗑️ **Apagar Registro**")
        id_para_deletar = st.number_input("Digite o ID para excluir", min_value=1, step=1)
        if st.button("Confirmar Exclusão", type="primary"):
            # Verifica se o ID existe antes de apagar
            check_id = conn.execute("SELECT id FROM transacoes WHERE id=?", (id_para_deletar,)).fetchone()
            if check_id:
                conn.execute("DELETE FROM transacoes WHERE id=?", (id_para_deletar,))
                conn.commit()
                st.warning(f"Registro ID {id_para_deletar} removido.")
                st.rerun()
            else:
                st.error("ID não encontrado.")

else:
    st.info("Nenhum dado cadastrado. Use o menu lateral para inserir a sua primeira transação!")