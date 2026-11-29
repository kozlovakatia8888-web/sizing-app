from dataclasses import dataclass, field, asdict
from typing import Optional
from datetime import datetime


@dataclass
class Fluid:
    id: Optional[int] = None
    name: str = ""
    density: float = 0.0          # кг/м³ (в коде используем 10³ кг/м³ → 1.0 = 1000 кг/м³)
    viscosity: float = 0.0        # мПа·с
    sound_speed: float = 0.0      # м/с
    conductivity: float = 0.0     # мкС/см
    notes: str = ""


@dataclass
class Device:
    id: Optional[int] = None
    model: str = ""
    type: str = ""                # ultrasonic / electromagnetic / vortex / coriolis
    min_flow: float = 0.0
    max_flow: float = 0.0
    min_temp: float = -273.0
    max_temp: float = 1000.0
    max_pressure: float = 0.0
    min_sound_speed: Optional[float] = None
    max_sound_speed: Optional[float] = None
    min_conductivity: Optional[float] = None
    min_reynolds: Optional[float] = None
    accuracy: float = 0.0
    description: str = ""
    manufacturer: str = ""
    datasheet_url: str = ""


@dataclass
class Project:
    id: Optional[int] = None
    name: str = ""
    customer: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = ""
    data: dict = field(default_factory=dict)   # все поля проекта (PA, VK, comments и т.д.)


@dataclass
class SizingResult:
    id: Optional[int] = None
    project_id: Optional[int] = None
    device_id: Optional[int] = None
    device_model: str = ""
    device_type: str = ""
    status: str = ""
    message: str = ""
    flow: float = 0.0
    temp: float = 0.0
    pressure: float = 0.0


@dataclass
class KnowledgeArticle:
    id: Optional[int] = None
    title: str = ""
    category: str = "Общее"
    keywords: str = ""              # через запятую
    content: str = ""
    source: str = ""
    priority: int = 0
    created_at: str = ""
    updated_at: str = ""