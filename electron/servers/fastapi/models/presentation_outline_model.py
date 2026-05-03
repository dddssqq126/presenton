from typing import List, Optional
from pydantic import BaseModel, Field


class SlideOutlineModel(BaseModel):
    content: str
    source_image_urls: List[str] = Field(default_factory=list)
    selected_image_url: Optional[str] = None


class PresentationOutlineModel(BaseModel):
    slides: List[SlideOutlineModel]

    def to_string(self):
        message = ""
        for i, slide in enumerate(self.slides):
            message += f"## Slide {i+1}:\n"
            message += f"  - Content: {slide} \n"
        return message
