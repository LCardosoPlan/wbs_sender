import requests
import json
from src.config import API_IBID_ENDPOINT_REQ, API_IBID_ENDPOINT_AUTH, API_IBID_USER, API_IBID_PASS, API_IBID_ENDPOINT_WBS
from src.logger import setup_logger

logger = setup_logger(__name__)

class IbidClient:
    def __init__(self):
        self.url_req = API_IBID_ENDPOINT_REQ
        self.url_auth = API_IBID_ENDPOINT_AUTH
        self.url_wbs = API_IBID_ENDPOINT_WBS
        self.user = API_IBID_USER
        self.password = API_IBID_PASS
        
        self.token = None
        self.headers = {
            "Content-Type": "application/json"
        }
        self.ultimo_erro = ""

    def _autenticar(self) -> bool:
        """
        Realiza a chamada ao endpoint /API/Token receber um novo token.
        """
        logger.info("Token atual expirado. Solicitando novo token de acesso...")
        
        payload = {
            "usuario": self.user,
            "Senha": self.password
        }

        try:
            response = requests.post(
                self.url_auth,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30
            )

            if response.status_code == 200:
                dados = response.json()
                self.token = dados.get("token")
                
                self.headers["Authorization"] = f"Bearer {self.token}"
                
                logger.info(f"Sucesso! Token valido ate: {dados.get('expiration')}")
                return True
            else:
                logger.error(f"[FALHA] Status: {response.status_code} - Resp: {response.text}")
                return False

        except Exception as e:
            logger.error(f"Falha de conexao: {e}")
            return False

    def enviar(self, payload: dict) -> bool:
        """
        Envia uma requisição. Se der 401, renova o token e tenta de novo.
        """
        self.ultimo_erro = ""
        if not self.token:
            if not self._autenticar():
                return False

        try:
            response = requests.post(
                self.url_req,
                json=payload,
                headers=self.headers,
                timeout=30
            )

            if response.status_code == 401:
                logger.info("[API 401] Token expirado. Tentando renovar...")
                
                if self._autenticar():
                    logger.info("[API RETRY] Reenviando requisicao com novo token...")
                    response = requests.post(
                        self.url_req,
                        json=payload,
                        headers=self.headers,
                        timeout=30
                    )
                else:
                    return False

            if response.status_code in [200, 201]:
                resp_json = response.json()
                if resp_json.get("status") == 1:
                    logger.info(f"[API OK] Enviado Req: {payload['codigoRequisicao']}-{payload['codigoItemRequisicao']} Status: {resp_json.get('status')} Mensagem: {resp_json.get('mensagem')} ID: {resp_json.get('id')}")
                    return True
                else:
                    mensagem_erro = resp_json.get('mensagem', 'Erro desconhecido retornado pela API')
                    logger.info(f"[API RECUSOU] Req: {payload['codigoRequisicao']}-{payload['codigoItemRequisicao']} Status: {resp_json.get('status')} Erro: {resp_json.get('mensagem')} ID: {resp_json.get('id')}")
                    self.ultimo_erro = str(mensagem_erro)
                    return False
            else:
                logger.info(f"[API FAIL] Erro HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Erro critico no envio: {e}")
            return False

    def enviar_lote_wbs(self, itens: list) -> bool:
        """
        Envia uma lista de objetos de custo (WBS) para a API em lote.
        Renova o token automaticamente em caso de 401.
        """
        self.ultimo_erro = ""
        if not self.token:
            if not self._autenticar():
                return False

        def _post():
            return requests.post(
                self.url_wbs,
                json=itens,
                headers=self.headers,
                timeout=60
            )

        try:
            response = _post()

            if response.status_code == 401:
                logger.info("[WBS 401] Token expirado. Renovando...")
                if self._autenticar():
                    response = _post()
                else:
                    return False

            if response.status_code in [200, 201]:
                logger.info(f"[WBS OK] {len(itens)} itens enviados com sucesso.")
                return True
            else:
                self.ultimo_erro = response.text
                logger.error(f"[WBS FAIL] HTTP {response.status_code}: {response.text}")
                return False

        except Exception as e:
            logger.error(f"[WBS] Erro critico: {e}")
            return False