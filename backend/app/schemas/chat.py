from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    """Representa a pergunta feita para um documento registrado."""

    document_id: str = Field(
        ...,
        description="ID do documento/manual ingerido.",
        examples=["d759fa9d-c412-4ed2-be68-0448b5472102"],
    )

    question: str = Field(
        ...,
        min_length=3,
        description="Pergunta do usuario sobre o documento.",
        examples=["Como ligo a luz do veiculo?"],
    )

    k: int = Field(
        default=4,
        ge=1,
        le=10,
        description="Quantidade de chunks recuperados para montar o contexto.",
    )

    @field_validator("document_id")
    @classmethod
    def validate_document_id(cls, value: str) -> str:
        UUID(value)
        return value


class ChatResponse(BaseModel):
    """Representa a resposta do chat enviada para o cliente."""

    question: str
    answer: str
    sources: list[dict[str, Any]]
