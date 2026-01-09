# -*- coding: utf-8 -*-
# Importa do arquivo original que ja funciona
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from gerar_pdf import gerar_formulario_seedz_atlas
from .contract_formatter import format_contract_data

__all__ = [
    "gerar_formulario_seedz_atlas",
    "format_contract_data",
]
