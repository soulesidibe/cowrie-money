from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Transaction:
    source_app: str
    amount: int
    currency: str
    direction: str
    timestamp: str
    timestamp_precision: str
    transaction_type: str | None
    counterparty: str | None
    description: str
    raw_text: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class ExtractionError:
    app: str
    stage: str
    message: str

    def to_dict(self) -> dict:
        return asdict(self)
