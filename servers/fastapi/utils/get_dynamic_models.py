from typing import List
from pydantic import BaseModel, Field
from models.presentation_structure_model import PresentationStructureModel


class SlideOutlineLLMModel(BaseModel):
    content: str = Field(description="Markdown content for each slide")


class PresentationOutlineLLMModel(BaseModel):
    slides: List[SlideOutlineLLMModel] = Field(description="List of slide outlines")


def get_presentation_outline_model_with_n_slides(n_slides: int):
    class SlideOutlineModelWithNSlides(BaseModel):
        content: str = Field(
            description="Markdown content for each slide",
            min_length=100,
            max_length=1200,
        )

    class PresentationOutlineModelWithNSlides(BaseModel):
        slides: List[SlideOutlineModelWithNSlides] = Field(
            description="List of slide outlines",
            min_items=n_slides,
            max_items=n_slides,
        )

    return PresentationOutlineModelWithNSlides


def get_presentation_structure_model_with_n_slides(n_slides: int):
    class PresentationStructureModelWithNSlides(PresentationStructureModel):
        slides: List[int] = Field(
            description="List of slide layouts",
            min_items=n_slides,
            max_items=n_slides,
        )

    return PresentationStructureModelWithNSlides
