import sys
import pandas as pd
from api_client import IbidClient
from src.logger import setup_logger

logger = setup_logger("wbs_sender")

# ── Configurações ────────────────────────────────────────────────────
ARQUIVO_EXCEL = "wbs.xlsx"   # caminho para a planilha (relativo ou absoluto)

# Nomes das colunas na planilha (ajuste se necessário)
COL_WBS    = "WBS"
COL_STATUS = "Status"
COL_TIPO   = "Tipo"
# ────────────────────────────────────────────────────────────────────


def carregar_planilha(caminho: str) -> list[dict]:
    """
    Lê o Excel e converte cada linha no formato esperado pela API.
    Retorna uma lista de dicts prontos para envio.
    """
    logger.info(f"Carregando planilha: {caminho}")
    df = pd.read_excel(caminho, dtype=str)   # lê tudo como string primeiro

    # Valida colunas obrigatórias
    colunas_necessarias = {COL_WBS, COL_STATUS, COL_TIPO}
    faltando = colunas_necessarias - set(df.columns)
    if faltando:
        logger.error(f"Colunas faltando na planilha: {faltando}")
        sys.exit(1)

    itens = []
    for idx, row in df.iterrows():
        wbs    = str(row[COL_WBS]).strip()
        status = str(row[COL_STATUS]).strip().upper()
        tipo   = str(row[COL_TIPO]).strip()

        if not wbs or wbs == "NAN":
            logger.warning(f"Linha {idx + 2}: WBS vazio, ignorando.")
            continue

        ativo = status == "VIGENTE"

        itens.append({
            "codigoERP": wbs,
            "descricao": "",
            "ativo": ativo,
            "tipoObjetoCustoERP": tipo
        })

    logger.info(f"{len(itens)} itens carregados da planilha.")
    return itens


def main():
    itens = carregar_planilha(ARQUIVO_EXCEL)

    if not itens:
        logger.warning("Nenhum item encontrado. Encerrando.")
        return

    client = IbidClient()
    sucesso = client.enviar_lote_wbs(itens)

    if sucesso:
        logger.info("✓ Envio concluído com sucesso!")
    else:
        logger.error(f"✗ Falha no envio. Último erro: {client.ultimo_erro}")
        sys.exit(1)


if __name__ == "__main__":
    main()