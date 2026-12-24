from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator


GuideText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]


class LearningStage(BaseModel):
    stage: GuideText
    topics: list[GuideText] = Field(min_length=1, max_length=6)
    outcome: GuideText


class ResearchDirection(BaseModel):
    name: GuideText
    background_and_value: GuideText
    questions: list[GuideText] = Field(min_length=1, max_length=4)
    difficulty: Literal["入门", "进阶", "较难"]


class GuideResult(BaseModel):
    learning_path: Annotated[list[LearningStage], Field(min_length=4, max_length=4)] | None
    learning_path_reason: GuideText | None = None
    research_directions: list[ResearchDirection] = Field(min_length=3, max_length=5)

    @model_validator(mode="after")
    def check_learning_path(self):
        if self.learning_path is None and self.learning_path_reason is None:
            raise ValueError("学习路线不适用时需要说明原因")
        if self.learning_path is not None and self.learning_path_reason is not None:
            raise ValueError("提供学习路线时无需填写不适用原因")
        return self
