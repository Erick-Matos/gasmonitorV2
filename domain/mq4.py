import math
from typing import Optional
from .sensor_base import Sensor

# --- Constantes de Engenharia ---
VCC = 5.0
RL_OHMS = 10000.0  # ResistÇ¦ncia de carga (RL)
# RelaÇõÇœo RS/R0 em ar limpo para o MQ-4 (datasheet)
CLEAN_AIR_RATIO = 4.4

# --- ParÇ½metros de CalibraÇõÇœo GLP (GÇ­s Liquefeito de PetrÇüleo) ---
# Coeficientes ajustados para a curva de sensibilidade do GLP no MQ-4
GLP_CURVA = {
    "A": 99.2,   
    "B": -1.52,  
    "GAS_ALVO": "GLP"
}

class MQ4(Sensor):
    """
    Representa o sensor MQ-4 (GÇ­s Metano/GLP).
    ContÇ¸m a lÇügica pura de domÇðnio para cÇ­lculo de RS, R0 e PPM.
    """
    def __init__(self, sensor_id: str, initial_ro: float = 22000.0):
        super().__init__(sensor_id, "MQ4")
        self.ro = initial_ro
        self.is_calibrated = (initial_ro > 0)

    # --- MÇ¸todos de ConversÇœo e CÇ­lculo ---

    @staticmethod
    def _ads1115_raw_to_volts(raw: int) -> float:
        """ Converte o valor RAW do ADS1115 em Volts. """
        # Assume ganho = 2/3 (¶ñ6.144V), resoluÇõÇœo de 0.1875mV por bit
        return raw * 0.0001875

    @staticmethod
    def _calculate_rs(voltage: float) -> Optional[float]:
        """ Calcula a resistÇ¦ncia do sensor (RS) a partir da tensÇœo de saÇðda (Vout). """
        if voltage <= 0 or voltage >= VCC:
            return None
        # FÇürmula: RS = RL * (VCC - Vout) / Vout
        return RL_OHMS * ((VCC - voltage) / voltage)

    def _calculate_ppm(self, rs_ohms: Optional[float]) -> float:
        """ Calcula a concentraÇõÇœo em PPM (Partes por MilhÇœo) do gÇ­s GLP. """
        if rs_ohms is None or self.ro == 0:
            return 0.0
        
        rs_r0 = rs_ohms / self.ro
        
        # FÇürmula: ppm = A * (Rs/R0)^B
        try:
            ppm = GLP_CURVA["A"] * (rs_r0 ** GLP_CURVA["B"])
            return max(0.0, ppm)
        except OverflowError:
            return 99999.99 # Valor mÇ­ximo seguro
        except ValueError:
            return 0.0

    # --- Interface de DomÇðnio ---

    def process_raw_data(self, raw_value: int) -> dict:
        """
        Processa o valor RAW e retorna todos os resultados de domÇðnio.
        """
        voltage = self._ads1115_raw_to_volts(raw_value)
        rs = self._calculate_rs(voltage)
        ppm = self._calculate_ppm(rs)
        
        return {
            "raw_value": raw_value,
            "voltage": voltage,
            "rs": rs,
            "ro": self.ro,
            "ppm": ppm,
            "gas_alvo": GLP_CURVA["GAS_ALVO"]
        }

    def calibrate(self, rs_list: list[float]) -> float:
        """
        Calcula e define o novo R0 (resistÇ¦ncia do sensor em ar limpo).
        """
        if not rs_list:
            raise ValueError("A lista de leituras RS para calibraÇõÇœo nÇœo pode ser vazia.")
        
        # O R0 Ç¸ a mÇ¸dia das resistÇ¦ncias do sensor (RS) dividida pelo fator de ar limpo do MQ-4 (≈4.4).
        new_ro = (sum(rs_list) / len(rs_list)) / CLEAN_AIR_RATIO
        self.ro = new_ro
        self.is_calibrated = True
        return new_ro

    def get_ro(self) -> float:
        return self.ro

    def __repr__(self):
        return f"MQ4(id='{self.id}', ro={self.ro:.2f}, calibrated={self.is_calibrated})"
