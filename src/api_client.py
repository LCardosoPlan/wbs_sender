import requests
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