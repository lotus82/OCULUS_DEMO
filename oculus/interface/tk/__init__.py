#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Пакет интерфейса Tkinter для OCULUS
"""

from .main_data_ui import OculusDataUI
from .patients_window import PatientsWindow
from .inspections_window import InspectionsWindow
from .audit_window import AuditWindow, StatsWindow

__all__ = [
    'OculusDataUI',
    'PatientsWindow', 
    'InspectionsWindow',
    'AuditWindow',
    'StatsWindow'
] 